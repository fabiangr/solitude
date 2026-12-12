#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Zug-Steuerung für Solitude: Gesten, Klicks und Gleiten des Bretts.

Der DragController bündelt, was zwischen Maus/Touch und Spielmodell
läuft: Doppelklick-Erkennung, Nachziehstapel-Klicks, Ziehen von Karten-
folgen mit Schwebekarten, die Überlappungs-Ablage und das Gleiten an
die Zielposition. Die Gesten des Bretts (drag-begin/update/end/cancel)
hängen hier; das Fenster (main.py) behält Fensterlogik, Dialoge und den
Brett-Neuaufbau — der Controller ruft `refresh_ui`/`_finish_drop` als
Kollaborateure auf.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gtk  # noqa: E402  (require_version geht voraus)

from .board_layout import (
    CARD_HEIGHT,
    CARD_WIDTH,
    FACE_UP_OFFSET,
    pile_offsets,
)
from .game import Game, Pile, TableauPile, Waste
from .glide import Glide

if TYPE_CHECKING:
    from .board_view import BoardView
    from .main import MainWindow
    from .game import Card

# Konstanten der Zeiger-Interpretation (Brett-Geometrie: board_layout)
STOCK_CLICK_THRESHOLD = 8  # max. Bewegung, die noch als Stock-Klick zählt
DOUBLE_CLICK_DISTANCE = 5  # max. Abstand zweier Presses eines Doppelklicks
DOUBLE_CLICK_TIME_MS = 400  # Fallback, falls Gtk.Settings nicht abfragbar
DROP_GLIDE_SPEED_PX_S = 1500  # Geschwindigkeit, mit der Karten zum Ziel gleiten


@dataclass
class DragState:
    """Zustand eines laufenden Karten-Drags."""

    ghost: Gtk.Fixed  # schwebende Kopie(n), folgt dem Cursor
    pile: Pile
    cards: list[Card]
    base_x: int  # Basis-X im Brett-Grundriss
    base_y: float  # Basis-Y im Brett-Grundriss
    tail_offset: float  # Basis-Versatz der Folgekarten (gestauchte Säulen)
    last_px: int  # zuletzt zugewiesene Position (skaliert)
    last_py: int


class DragController:
    """Gesten-Handling und Zug-Orchestrierung des Spielfelds.

    Öffentliche API: `press`/`move`/`release`/`cancel` (gestenfrei, auch
    von Tests genutzt), die Gesten-Callbacks `on_begin`…`on_cancel`
    (an das Gtk.GestureDrag des Bretts verkabelt) sowie `discard` für
    den Brett-Neuaufbau. Fenster, Brett und Modell kommen als
    Kollaborateure herein.
    """

    def __init__(self, window: MainWindow, board_view: BoardView, game: Game):
        self._window = window
        self._board_view = board_view
        self._game = game
        self._drag: DragState | None = None
        self._glide_obj: Glide | None = None  # laufendes Gleiten zum Ziel
        # Geschwindigkeit des Gleitens (0 = sofort): `speed` liest live
        # aus den Einstellungen; Tests setzen einen Override
        self._speed_override: int | None = None
        self._stock_pressed = False  # Druck auf den Nachziehstapel
        self.last_press: tuple[float, float, float] | None = None  # Zeit, X, Y

    # ------------------------------------------------------------------
    # Gesten-Einstiegspunkte (Verkabelung im Fenster, main.py)
    # ------------------------------------------------------------------

    def on_begin(self, _gesture, x: float, y: float) -> None:
        self.press(x, y)

    def on_update(self, _gesture, offset_x: float, offset_y: float) -> None:
        self.move(offset_x, offset_y)

    def on_end(self, _gesture, offset_x: float, offset_y: float) -> None:
        self.release(offset_x, offset_y)

    def on_cancel(self, _gesture, _sequence) -> None:
        self.cancel()

    # ------------------------------------------------------------------
    # Gestenfreie API
    # ------------------------------------------------------------------

    @property
    def state(self) -> DragState | None:
        """Laufender Drag oder None."""
        return self._drag

    @property
    def glide(self) -> Glide | None:
        """Laufendes Gleiten oder None — ein beendetes Gleiten zählt als None."""
        if self._glide_obj is not None and self._glide_obj.finished:
            return None
        return self._glide_obj

    @property
    def speed(self) -> int:
        """Geschwindigkeit des Gleitens in Pixeln je Sekunde (0 = sofort).

        Tests setzen einen Override, um deterministisch synchron zu
        prüfen — Einstellungs-Änderungen überschreiben ihn nicht.
        """
        if self._speed_override is not None:
            return self._speed_override
        return DROP_GLIDE_SPEED_PX_S if self._window._prefs.animate_moves else 0

    @speed.setter
    def speed(self, value: int) -> None:
        self._speed_override = value

    def discard(self) -> None:
        """Laufendes Gleiten und Drag verwerfen (Brett wird neu aufgebaut)."""
        glide = self.glide
        if glide is not None:
            # Schwebekarte fällt mit dem Rest weg
            glide.cancel()
        if self._drag is not None:
            self._board_view.remove(self._drag.ghost)
            self._drag = None

    def press(self, x: float, y: float) -> None:
        """Press auf dem Brett: Doppelklick auswerten, Ziehfähigkeit prüfen, Stock merken."""
        glide = self.glide
        if glide is not None:
            # Noch laufendes Gleiten sofort abschließen: Das Brett muss
            # konsistent zum Modell sein, bevor neue Eingaben ausgewertet
            # werden
            glide.finish()
        is_double = self._is_double_click(x, y)
        self.last_press = (time.monotonic(), x, y)
        # Doppelklick: oberste Karte direkt auf die passende Foundation
        # befördern — passt sie nirgendwohin, startet ganz normal ein Drag
        if is_double and self._auto_move_to_foundation(x, y):
            return
        hit = self._board_view.entry_at(x, y)
        if hit is None:
            return
        _widget, wx, wy, pile = hit
        # Nachziehstapel: Druck merken — beim Loslassen ohne Bewegung
        # wird eine Karte gezogen (bzw. der Waste zurückgedreht)
        if pile is self._game.stock:
            self._stock_pressed = True
            return
        card = _widget.card
        if card is None:
            return
        # Ziehbare Kartenfolge nach Klondike-Regeln (offene Folge ab der
        # gefassten Karte; bei Waste/Foundation nur die Oberste)
        cards = self._game.take_sequence(pile, card)
        if not cards:
            return
        self._begin_drag(pile, cards, wx, wy)

    def move(self, offset_x: float, offset_y: float) -> None:
        """Schwebekarte folgt dem Cursor (versetzt zur Ausgangsposition)."""
        drag = self._drag
        if drag is None:
            return
        px, py = self._drag_point(drag, offset_x, offset_y)
        if (px, py) == (drag.last_px, drag.last_py):
            return
        self._board_view.move(drag.ghost, px, py)
        drag.last_px = px
        drag.last_py = py
        # Rückmeldung: Wo würden die Karten landen? Das gültige Ziel trägt
        # einen Akzentring, damit vor dem Loslassen klar ist, was passiert.
        self._board_view.set_highlight(
            self._board_view.overlap_target(drag, self._game.can_drop)
        )

    def release(self, offset_x: float, offset_y: float) -> None:
        """Drag-Ende: regelkonform ablegen oder Karten zurücklegen."""
        drag = self._drag
        self._board_view.set_highlight(None)  # Markierung endet mit dem Zug
        if drag is None:
            if self._stock_pressed:
                self._stock_pressed = False
                if math.hypot(offset_x, offset_y) <= STOCK_CLICK_THRESHOLD:
                    self._game.draw_from_stock()
                    self._window.refresh_ui()
            return
        # Maßgeblich ist die Endposition der Schwebekarte — die Karten
        # "hängen" optisch an dieser Position, nicht am Cursor
        drag.last_px, drag.last_py = self._drag_point(drag, offset_x, offset_y)
        target = self._board_view.overlap_target(drag, self._game.can_drop)
        if target is not None and self._game.drop_cards(target, drag.cards):
            # Aufdeckung der Quellsäule erst jetzt: die Karten wurden
            # erfolgreich woanders abgelegt
            self._game.reveal_tableau_top(drag.pile)
        else:
            self._game.restore_cards(drag.pile, drag.cards)
        self._drag = None
        # Das Brett zeigt den neuen Zustand erst, wenn die Schwebekarten
        # an ihrer neuen Position angekommen sind — sie gleiten dorthin
        position = self._board_view.card_position(drag.cards[0])
        if position is None:
            self._window._finish_drop()
            return
        to_px, to_py = self._board_view.pixel_position(position[0], position[1])
        self._start_glide(
            drag.ghost,
            drag.last_px, drag.last_py,
            to_px, to_py,
            on_done=self._window._finish_drop,
        )

    def cancel(self) -> None:
        """Abgebrochener Drag (z. B. durch System): Karte zurück, Brett neu."""
        self._board_view.set_highlight(None)
        if self._drag is not None:
            self._game.restore_cards(self._drag.pile, self._drag.cards)
            self._window.refresh_ui()

    # ------------------------------------------------------------------
    # Zug-Aufbau und Gleiten
    # ------------------------------------------------------------------

    def _begin_drag(self, pile: Pile, cards: list[Card], x: int, y: float) -> None:
        """Startet einen Drag: Karten aus dem Modell nehmen und schweben lassen.

        Karten sofort aus dem Modell nehmen: refresh_ui() zeigt an der
        Quelle dann die neue oberste Karte (bzw. den leeren Platz) und
        deckt verdeckte Tableau-Karten auf — nicht erst beim Ablegen.
        """
        # Versatz der Folgekarten im Brett: gestauchte Säulen haben einen
        # engeren Versatz als FACE_UP_OFFSET — die Schwebekarten sollen
        # so aussehen wie die gefasste Folge und nicht auseinandergezogen
        tail_offset = float(FACE_UP_OFFSET)
        if len(cards) > 1:
            face_down = sum(1 for card in pile if not card.face_up)
            _, tail_offset = pile_offsets(
                face_down, len(pile) - face_down, self._board_view.budget
            )
        self._game.remove_cards(pile, cards)
        self._window.refresh_ui()
        # Schwebende Kopie(n) der gezogenen Karten, über allem anderen
        px, py = self._board_view.pixel_position(x, y)
        ghost = self._board_view.show_drag_ghost(cards, px, py, tail_offset)
        self._drag = DragState(
            ghost=ghost, pile=pile, cards=cards, base_x=x, base_y=y,
            last_px=px, last_py=py, tail_offset=tail_offset,
        )

    def _drag_point(
            self, drag: DragState, offset_x: float, offset_y: float
    ) -> tuple[int, int]:
        """Schwebekarten-Position, an den Bretträndern geklemmt.

        Die Schwebekarten bleiben vollständig im sichtbaren Bereich
        (das Brett füllt ihn aus) — die Karten „stoßen“ am Rand an.
        """
        card_w = round(CARD_WIDTH * self._board_view.scale)
        card_h = round(CARD_HEIGHT * self._board_view.scale)
        height = card_h + round(
            (len(drag.cards) - 1) * drag.tail_offset * self._board_view.scale
        )
        base_px, base_py = self._board_view.pixel_position(drag.base_x, drag.base_y)
        px = round(base_px + offset_x)
        py = round(base_py + offset_y)
        return (
            min(max(px, 0), self._board_view.get_width() - card_w),
            min(max(py, 0), self._board_view.get_height() - height),
        )

    def _start_glide(
            self,
            ghost: Gtk.Widget,
            from_px: int,
            from_py: int,
            to_px: int,
            to_py: int,
            on_done: Callable[[], None] | None = None,
    ) -> None:
        """Lässt eine Schwebekarte von (from_px, from_py) zum Ziel gleiten.

        Mit Geschwindigkeit 0 oder zusammenfallenden Positionen endet
        das Gleiten sofort (ohne Zeitgeber) — Tests nutzen das für ein
        deterministisches, synchrones Verhalten.
        """
        glide = Glide(
            self._board_view, ghost,
            from_px, from_py, to_px, to_py,
            speed_px_s=self.speed,
            on_done=on_done,
        )
        self._glide_obj = glide
        glide.start()

    # ------------------------------------------------------------------
    # Doppelklick: oberste Karte direkt auf die passende Foundation
    # ------------------------------------------------------------------

    def _auto_move_to_foundation(self, x: float, y: float) -> bool:
        """Befördert die Karte am Punkt regelkonform auf eine Foundation.

        Nur offene oberste Karten von Tableau oder Waste kommen infrage;
        gewählt wird die erste Foundation, die die Karte laut Regeln
        aufnimmt — sie gleitet dort als Schwebekarte hin. Passt die
        Karte nirgendwohin (oder ist nicht einzeln entnehmbar),
        geschieht nichts und der Press fällt ins normale Drag-Verhalten
        zurück.
        """
        hit = self._board_view.entry_at(x, y)
        if hit is None:
            return False
        _widget, wx, wy, pile = hit
        card = _widget.card
        if (card is None or not card.face_up
                or not isinstance(pile, (Waste, TableauPile))):
            return False
        cards = self._game.take_sequence(pile, card)
        if len(cards) != 1:
            return False  # Foundations nehmen nur einzelne Karten auf
        target = next(
            (f for f in self._game.foundations if self._game.can_drop(f, cards)),
            None,
        )
        if target is None:
            return False
        # Karte an der Quelle aus dem Modell nehmen; das Brett zeigt den
        # neuen Quell-Stand sofort (wie beim Drag), das Ziel erst mit der
        # Ankunft des Gleitens — sonst stünde die Karte doppelt da
        self._game.remove_cards(pile, cards)
        self._window.refresh_ui()
        self._game.drop_cards(target, cards)
        # Aufdeckung der Quellsäule wie bei jedem erfolgreichen Ablegen
        self._game.reveal_tableau_top(pile)
        # Karte gleitet als Schwebekarte von ihrer alten Position zur
        # Foundation; der Gewinn-Dialog wartet auf die Ankunft
        old_px, old_py = self._board_view.pixel_position(wx, wy)
        position = self._board_view.card_position(cards[0])
        if position is None:
            self._window._finish_drop()
            return True
        ghost = self._board_view.show_drag_ghost(
            cards, old_px, old_py, tail_offset=0.0
        )
        to_px, to_py = self._board_view.pixel_position(position[0], position[1])
        self._start_glide(
            ghost, old_px, old_py,
            to_px, to_py,
            on_done=self._window._finish_drop,
        )
        return True

    def _is_double_click(self, x: float, y: float) -> bool:
        """True, wenn dieser Press zeitlich und örtlich am vorigen hängt."""
        if self.last_press is None:
            return False
        last_time, last_x, last_y = self.last_press
        elapsed_ms = (time.monotonic() - last_time) * 1000
        if elapsed_ms > self._double_click_time_ms():
            return False
        return math.hypot(x - last_x, y - last_y) <= DOUBLE_CLICK_DISTANCE

    @staticmethod
    def _double_click_time_ms() -> int:
        """Doppelklick-Intervall aus den GTK-Einstellungen (Fallback 400 ms)."""
        settings = Gtk.Settings.get_default()
        if settings is None:
            return DOUBLE_CLICK_TIME_MS
        return settings.get_property("gtk-double-click-time")



