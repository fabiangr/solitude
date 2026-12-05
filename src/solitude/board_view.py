#!/usr/bin/env python3
"""Brett-Ansicht für solitude: Karten-Widgets positionieren und befragen.

Das BoardView-Widget (ein Gtk.Fixed) besitzt die Karten-Einträge, den
Anzeige-Maßstab und die Schwebekarten eines Drags; es beantwortet
räumliche Fragen (Treffertest, Überlappungs-Ziel) und wendet den
Brett-Maßstab an. Die Spielregeln bleiben im Modell (game.py), die
Eingabe-Interpretation im Fenster (main.py) — Regeln fließen nur als
Prädikat hier ein, das Modell nur als Positionsquelle.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gtk  # noqa: E402  (gi.require_version geht voraus)

try:
    from .board_layout import (
        BOARD_DESIGN_HEIGHT,
        BOARD_DESIGN_WIDTH,
        CARD_HEIGHT,
        CARD_WIDTH,
        fit_scale,
        iter_positions,
    )
    from .card_widget import CardWidget
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from board_layout import (
        BOARD_DESIGN_HEIGHT,
        BOARD_DESIGN_WIDTH,
        CARD_HEIGHT,
        CARD_WIDTH,
        fit_scale,
        iter_positions,
    )
    from card_widget import CardWidget

if TYPE_CHECKING:
    from .game import Card, Game, Pile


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


class BoardView(Gtk.Fixed):
    """Spielfeld: Karten fest positioniert (Gtk.Fixed), Maßstab und Treffer.

    Die EXTERNAL-Richtlinie zeichnet niemals Scrollbalken: Das Brett
    wird per fit_scale stets in den sichtbaren Bereich eingepasst,
    der umgebende Viewport clippt lediglich übergroße Zwischenzustände.
    """

    def __init__(self):
        super().__init__()
        # (CardWidget, Basis-X, Basis-Y, Stapel) — Positionen in Brett-Grundriss
        self._entries: list[tuple[CardWidget, int, float, Pile]] = []
        self._scale = 1.0  # aktueller Brett-Maßstab

    @property
    def scale(self) -> float:
        """Aktueller Brett-Maßstab."""
        return self._scale

    @property
    def entries(self) -> list[tuple[CardWidget, int, float, Pile]]:
        """Karten-Einträge in Zeichnreihenfolge (Lesezugriff für Abfragen)."""
        return self._entries

    # ------------------------------------------------------------------
    # Aufbau und Skalierung
    # ------------------------------------------------------------------

    def rebuild(self, game: Game) -> None:
        """Baut das Brett anhand des Spielmodells vollständig neu auf."""
        self._clear()
        for card, x, y, pile in iter_positions(game):
            self._place(card, x, y, pile)

    def _clear(self) -> None:
        """Entfernt alle Karten-Widgets (GTK 4: Kinder manuell iterieren)."""
        child = self.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.remove(child)
            child = next_child
        self._entries.clear()

    def _place(self, card: Card | None, x: int, y: float, pile: Pile) -> None:
        """Setzt eine Karte (oder einen Leer-Platzhalter) für `pile` aufs Brett."""
        widget = CardWidget(card, face_up=card.face_up if card else True)
        self.put(widget, x, y)
        self._entries.append((widget, x, y, pile))

    def rescale(self, width: float, height: float, force: bool = False) -> None:
        """Berechnet den Brett-Maßstab neu und wendet ihn auf alle Karten an.

        Der Maßstab streckt den Brett-Grundriss min-fit auf den
        verfügbaren Spielfeldbereich (fit_scale); limitierend ist die
        Richtung, in der relativ zum Grundriss weniger Platz vorhanden
        ist — das Seitenverhältnis bleibt erhalten. Der Grundriss ist
        fix (inkl. gestauchter Säulen): Die Kartengröße hängt damit
        ausschließlich von der Fenstergröße ab.
        """
        if width <= 0 or height <= 0:
            return  # vor dem ersten echten Layout-Pass
        scale = fit_scale(width, height, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT)
        if not force and abs(scale - self._scale) < 1e-3:
            return  # Maßstab unverändert
        self._scale = scale
        for widget, x, y, _pile in self._entries:
            widget.set_scale(scale)
            self.move(widget, round(x * scale), round(y * scale))

    # ------------------------------------------------------------------
    # Räumliche Abfragen
    # ------------------------------------------------------------------

    def entry_at(
            self, px: float, py: float
    ) -> tuple[CardWidget, int, float, Pile] | None:
        """Oberstes Karten-Widget am Punkt (skalierte Board-Koordinaten)."""
        for widget, x, y, pile in reversed(self._entries):
            wx = round(x * self._scale)
            wy = round(y * self._scale)
            if (wx <= px < wx + round(CARD_WIDTH * self._scale)
                    and wy <= py < wy + round(CARD_HEIGHT * self._scale)):
                return widget, x, y, pile
        return None

    def overlap_target(
            self,
            drag: DragState,
            accepts: Callable[[Pile, list[Card]], bool],
    ) -> Pile | None:
        """Stapel, den die schwebenden Karten am meisten überdecken.

        Maßgeblich ist die optische Überlappung: Das Rechteck der
        schwebenden Kartenfolge wird mit dem sichtbar obersten Blatt
        jedes Stapels verglichen. Gewählt wird unter den regelkonformen
        Zielen (`accepts`) der Stapel mit der größten Überlappungs-
        fläche — Karten landen so „magnetisch" auf dem Stapel, den sie
        überdecken, unabhängig von der genauen Cursor-Position.
        Der Quellstapel wird nie gewählt.
        """
        card_w = round(CARD_WIDTH * self._scale)
        card_h = round(CARD_HEIGHT * self._scale)
        gx, gy = drag.last_px, drag.last_py
        gw, gh = card_w, card_h
        if len(drag.cards) > 1:
            # Folgekarten ragen unterhalb des obersten Blatts heraus
            gh += round(
                (len(drag.cards) - 1) * drag.tail_offset * self._scale
            )

        # Sichtbar oberstes Blatt je Stapel: Die Einträge liegen in
        # Zeichnreihenfolge, also gewinnt der letzte Eintrag eines
        # Stapels. Der Quellstapel scheidet aus.
        top_positions: dict[Pile, tuple[int, int]] = {}
        for _widget, x, y, pile in self._entries:
            if pile is not drag.pile:
                top_positions[pile] = (round(x * self._scale), round(y * self._scale))

        best_pile: Pile | None = None
        best_area = 0.0
        for pile, (wx, wy) in top_positions.items():
            if not accepts(pile, drag.cards):
                continue  # Stock/Waste und regelwidrige Ziele nie wählen
            overlap_w = min(gx + gw, wx + card_w) - max(gx, wx)
            overlap_h = min(gy + gh, wy + card_h) - max(gy, wy)
            if overlap_w <= 0 or overlap_h <= 0:
                continue
            area = overlap_w * overlap_h
            if area > best_area:
                best_area = area
                best_pile = pile
        return best_pile

    # ------------------------------------------------------------------
    # Schwebekarten (Drag)
    # ------------------------------------------------------------------

    def show_drag_ghost(
            self, cards: list[Card], px: int, py: int, tail_offset: float
    ) -> Gtk.Fixed:
        """Schwebende Kopie(n) der gezogenen Karten, über allem anderen."""
        ghost = Gtk.Fixed()
        for index, seq_card in enumerate(cards):
            layer = CardWidget(seq_card, face_up=True)
            layer.set_scale(self._scale)
            ghost.put(layer, 0, round(index * tail_offset * self._scale))
        self.put(ghost, px, py)
        return ghost
