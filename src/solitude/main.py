#!/usr/bin/env python3
"""Hauptanwendung: GTK-4.0-Fenster mit Klondike-Darstellung.

Aufbau und Anzeige des Spielbretts; der Spielzustand liegt vollständig
in game.py. Das Fenster liest das Modell und rendert es per CardWidget
(card_widget.py).
"""

import math
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio

# Module: als installiertes Paket relativ, beim Skript-Start direkt
try:
    from .card_widget import CardWidget, CARD_HEIGHT, CARD_WIDTH
    from .game import Card, Game, Pile, TableauPile, Waste
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from card_widget import CardWidget, CARD_HEIGHT, CARD_WIDTH
    from game import Card, Game, Pile, TableauPile, Waste

# ---------------------------------------------------------------------------
# Spielfeld-Geometrie (klassisches Klondike-Layout)
# ---------------------------------------------------------------------------

COLUMN_GAP = 10  # horizontale Lücke zwischen Spalten
COLUMN_PITCH = CARD_WIDTH + COLUMN_GAP  # Spaltenraster: Kartenbreite + Lücke
TABLEAU_TOP = CARD_HEIGHT + 16  # Y-Position der 7 Spielsäulen
FACE_DOWN_OFFSET = 12  # vertikaler Versatz verdeckter Karten
FACE_UP_OFFSET = 24  # vertikaler Versatz offener Karten

BOARD_MARGINS = 12  # Rand um das gesamte Layout
CONTROL_MARGINS = 6  # Rand um Kopfzeile und Spielfeld

STOCK_CLICK_THRESHOLD = 8  # max. Bewegung, die noch als Stock-Klick zählt
DOUBLE_CLICK_DISTANCE = 5  # max. Abstand zweier Presses eines Doppelklicks
DOUBLE_CLICK_TIME_MS = 400  # Fallback, falls Gtk.Settings nicht abfragbar
DROP_GLIDE_MS = 500  # Dauer, in der Karten beim Loslassen zum Ziel gleiten

MIN_WINDOW_WIDTH = 800  # Mindestfenstergröße (auch Default)
MIN_WINDOW_HEIGHT = 600

# Grundriss des Bretts in Basisgröße — Grundlage der Brett-Skalierung:
# 7 Spalten breit; vertikal die längste Säule der klassischen
# Startverteilung (6 verdeckte + 1 offene Karte).
BOARD_DESIGN_WIDTH = 6 * COLUMN_PITCH + CARD_WIDTH
BOARD_DESIGN_HEIGHT = TABLEAU_TOP + 6 * FACE_DOWN_OFFSET + FACE_UP_OFFSET + CARD_HEIGHT


def _set_margins(widget: Gtk.Widget, margin: int) -> None:
    """Setzt identische Ränder an allen vier Seiten."""
    widget.set_margin_top(margin)
    widget.set_margin_bottom(margin)
    widget.set_margin_start(margin)
    widget.set_margin_end(margin)


@dataclass
class _DragState:
    """Zustand eines laufenden Karten-Drags."""

    ghost: Gtk.Fixed  # schwebende Kopie(n), folgt dem Cursor
    pile: Pile
    cards: list[Card]
    base_x: int  # Basis-X im Brett-Grundriss
    base_y: int  # Basis-Y im Brett-Grundriss
    last_px: int  # zuletzt zugewiesene Position (skaliert)
    last_py: int


@dataclass
class _GlideAnim:
    """Laufende Gleit-Animation: Schwebekarte wandert zum Ablageziel."""

    ghost: Gtk.Widget  # schwebende Karte(n), gleiten zum Ziel
    from_px: int  # Startposition (skaliert)
    from_py: int
    to_px: int  # Zielposition (skaliert)
    to_py: int
    start_us: int  # Frame-Zeit des ersten Ticks (0 = noch nicht gelaufen)
    tick_id: int  # 0 = kein Tick-Callback registriert
    on_done: Callable[[], None] | None  # Aktion nach dem Ankommen


class MyApp(Adw.Application):
    """Hauptanwendung: hält die App-Actions, aber keinen Spielzustand."""

    def __init__(self):
        super().__init__(
            application_id="com.example.solitude",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self.connect("activate", self.on_activate)
        self.connect("startup", self.on_startup)

    def on_startup(self, _application) -> None:
        """Legt App-Actions und Tastenkürzel an (GNOME-Pattern: Actions + Accels)."""
        actions = {
            "about": self.on_about_activate,
            "new-game": self.on_new_game_activate,
        }
        for name, handler in actions.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)

        self.set_accels_for_action("app.new-game", ["<primary>N"])

    def on_activate(self, _application) -> None:
        """Erzeugt das Hauptfenster (falls noch nicht vorhanden)."""
        win = self.props.active_window
        if not win:
            win = MyWindow(application=self)
            win.present()

    # ------------------------------------------------------------------
    # Action-Handler (Signatur: SimpleAction.activate → action, parameter)
    # ------------------------------------------------------------------

    def on_new_game_activate(self, _action, _parameter) -> None:
        """App-Action 'new-game': Rückfrage zeigen, dann neue Partie."""
        if self.props.active_window:
            self.props.active_window.confirm_new_game()

    def on_about_activate(self, _action, _parameter) -> None:
        """Zeigt den About-Dialog."""
        about_dialog = Adw.AboutDialog()
        about_dialog.set_application_name("solitude")
        about_dialog.set_version("1.0.0")
        about_dialog.set_authors(["Your Name"])
        about_dialog.set_website("https://example.com")
        about_dialog.set_website_label("Website")
        about_dialog.present(self.props.active_window)

class MyWindow(Gtk.Window):
    """Hauptfenster: hält das Spielmodell und rendert es als Karten."""

    def __init__(self, application: Gtk.Application):
        super().__init__(application=application, title="solitude")
        self.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.set_size_request(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        self.game = Game()  # mischt und teilt klassisch aus
        self._scale = 1.0  # aktueller Brett-Maßstab
        # (CardWidget, Basis-X, Basis-Y, Stapel) — Positionen in Brett-Grundriss
        self._entries: list[tuple[CardWidget, int, int, Pile]] = []
        self._drag: _DragState | None = None
        self._glide: _GlideAnim | None = None  # laufendes Gleiten zum Ziel
        self._glide_ms = DROP_GLIDE_MS  # Dauer des Gleitens (0 = sofort)
        self._stock_pressed = False  # Druck auf den Nachziehstapel
        self._last_press: tuple[float, float, float] | None = None  # Zeit, X, Y
        self._win_dialog_open = False
        self._win_dialog = None
        self._confirm_dialog = None  # Rückfrage vor „Neu“
        self._layout_connected = False
        self.setup_ui()
        self.refresh_ui()
        # Fenster-Größenänderungen → Karten mit skalieren: das layout-
        # Signal des Fenstersurface feuert bei jedem Layout-Durchlauf,
        # u. a. nach Größenänderung (notify::allocation feuert in GTK4
        # bei dynamischen Größenänderungen nicht zuverlässig).
        self.connect("map", self._on_window_map)

    # ------------------------------------------------------------------
    # UI-Aufbau
    # ------------------------------------------------------------------

    def setup_ui(self) -> None:
        """Baut Kopfzeile, Toolbar und Spielfeld auf."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        _set_margins(box, BOARD_MARGINS)
        self.set_child(box)

        header_bar = Adw.HeaderBar()
        header_bar.set_title_widget(Gtk.Label(label="solitude"))
        self.set_titlebar(header_bar)

        box.append(self._build_toolbar())
        box.append(self._build_board())

    @staticmethod
    def _build_toolbar() -> Gtk.Box:
        """Kopfzeile mit dem Neu-Button, gebunden an die App-Action."""
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        _set_margins(toolbar, CONTROL_MARGINS)

        new_button = Gtk.Button(label="Neu")
        # GNOME-Pattern: Button löst die App-Action aus statt eines Signals
        new_button.set_action_name("app.new-game")
        toolbar.append(new_button)
        return toolbar

    def _build_board(self) -> Gtk.ScrolledWindow:
        """Spielfeld: Karten fest positioniert (Gtk.Fixed) im Scrollbereich."""
        self.board = Gtk.Fixed()
        # Drag & Drop: Gestur am Brett — Events auf Karten "bubbeln" hoch;
        # die Verkabelung überlebt so jeden Neuaufbau via refresh_ui()
        drag = Gtk.GestureDrag()
        drag.set_button(1)  # nur primäre Taste bzw. Touch
        drag.connect("drag-begin", self._on_drag_begin)
        drag.connect("drag-update", self._on_drag_update)
        drag.connect("drag-end", self._on_drag_end)
        drag.connect("cancel", self._on_drag_cancel)
        self.board.add_controller(drag)
        game_area = Gtk.ScrolledWindow()
        game_area.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        game_area.set_child(self.board)
        game_area.set_vexpand(True)
        _set_margins(game_area, CONTROL_MARGINS)
        self.game_area = game_area
        return game_area

    # ------------------------------------------------------------------
    # Darstellung (liest ausschließlich den Zustand aus game.py)
    # ------------------------------------------------------------------

    def refresh_ui(self) -> None:
        """Baut das Spielbrett anhand des Spielmodells neu auf."""
        if self._glide is not None:
            # laufendes Gleiten verwerfen: Schwebekarte fällt mit dem Rest weg
            self._cancel_glide()
        if self._drag is not None:
            # laufenden Drag verwerfen: Schwebekarte entfernen
            self.board.remove(self._drag.ghost)
            self._drag = None
        self._clear_board()
        self._layout_board(self.game)
        self._apply_scale(force=True)

    def _clear_board(self) -> None:
        """Entfernt alle Karten-Widgets (GTK 4: Kinder manuell iterieren)."""
        child = self.board.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.board.remove(child)
            child = next_child
        self._entries.clear()

    def _place_card(
            self, card: Card | None, x: int, y: int, pile: Pile
    ) -> None:
        """Setzt eine Karte (oder einen Leer-Platzhalter) für `pile` aufs Brett."""
        widget = CardWidget(card, face_up=card.face_up if card else True)
        self.board.put(widget, x, y)
        self._entries.append((widget, x, y, pile))

    @staticmethod
    def _iter_layout(game: Game) -> Iterator[tuple[Card | None, int, int, Pile]]:
        """Erzeugt (Karte|None, x, y, Stapel) für das Brett im Grundriss.

        Reihenfolge wie beim Zeichnen: obere Reihe (Stock, Waste, 4
        Foundations), darunter die 7 Spielsäulen mit überlappenden
        Karten. Grundlage für den Brett-Aufbau und die Zielposition
        des Gleitens.
        """
        yield game.stock.top(), 0, 0, game.stock
        yield game.waste.top(), COLUMN_PITCH, 0, game.waste
        for index, foundation in enumerate(game.foundations):
            yield foundation.top(), (3 + index) * COLUMN_PITCH, 0, foundation
        for index, pile in enumerate(game.tableau):
            x = index * COLUMN_PITCH
            y = TABLEAU_TOP
            if pile.is_empty():
                yield None, x, y, pile
                continue
            for card in pile:
                yield card, x, y, pile
                y += FACE_UP_OFFSET if card.face_up else FACE_DOWN_OFFSET

    def _layout_board(self, game: Game) -> None:
        """Belegt das Brett anhand des Spielmodells neu."""
        for card, x, y, pile in self._iter_layout(game):
            self._place_card(card, x, y, pile)

    def _card_layout_position(self, card: Card) -> tuple[int, int] | None:
        """Grundriss-Position einer Karte im aktuellen Spielmodell."""
        for entry_card, x, y, _pile in self._iter_layout(self.game):
            if entry_card is card:
                return x, y
        return None

    # ------------------------------------------------------------------
    # Öffentliche API / Signal-Handler
    # ------------------------------------------------------------------

    def confirm_new_game(self) -> None:
        """Rückfrage, bevor ein laufendes Spiel verworfen wird."""
        dialog = Adw.AlertDialog(
            heading="Soll ein neues Spiel begonnen werden?",
            body="Das laufende Spiel geht dabei verloren.",
        )
        dialog.add_response("ja", "Ja")
        dialog.add_response("nein", "Nein")
        dialog.set_response_appearance("ja", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_close_response("nein")  # Esc zählt als „Nein“
        dialog.connect("response", self._on_confirm_new_game_response)
        self._confirm_dialog = dialog
        dialog.present(self)

    def _on_confirm_new_game_response(self, _dialog, response: str) -> None:
        """Rückfrage-Dialog: „Ja“ startet die neue Partie, sonst nichts."""
        self._confirm_dialog = None
        if response == "ja":
            self.new_game()

    def new_game(self) -> None:
        """Startet ein neues Spiel und aktualisiert die Anzeige."""
        self.game.new_game()
        self._win_dialog_open = False
        self._win_dialog = None
        self.refresh_ui()

    # ------------------------------------------------------------------
    # Drag & Drop und Stock (mit Klondike-Regeln)
    # ------------------------------------------------------------------

    def _on_drag_begin(self, _gesture, start_x: float, start_y: float) -> None:
        """Drag-Start: Doppelklick auswerten, Ziehfähigkeit prüfen, Stock merken."""
        if self._glide is not None:
            # Noch laufendes Gleiten sofort abschließen: Das Brett muss
            # konsistent zum Modell sein, bevor neue Eingaben ausgewertet
            # werden
            self._end_glide()
        is_double = self._is_double_click(start_x, start_y)
        self._last_press = (time.monotonic(), start_x, start_y)
        # Doppelklick: oberste Karte direkt auf die passende Foundation
        # befördern — passt sie nirgendwohin, startet ganz normal ein Drag
        if is_double and self._auto_move_to_foundation(start_x, start_y):
            return
        hit = self._entry_at(start_x, start_y)
        if hit is None:
            return
        _widget, x, y, pile = hit
        # Nachziehstapel: Druck merken — beim Loslassen ohne Bewegung
        # wird eine Karte gezogen (bzw. der Waste zurückgedreht)
        if pile is self.game.stock:
            self._stock_pressed = True
            return
        card = _widget.card
        if card is None:
            return
        # Ziehbare Kartenfolge nach Klondike-Regeln (offene Folge ab der
        # gefassten Karte; bei Waste/Foundation nur die Oberste)
        cards = self.game.take_sequence(pile, card)
        if not cards:
            return

        self._begin_drag(pile, cards, x, y)

    def _begin_drag(self, pile: Pile, cards: list[Card], x: int, y: int) -> None:
        """Startet einen Drag: Karten aus dem Modell nehmen und schweben lassen.

        Karten sofort aus dem Modell nehmen: refresh_ui() zeigt an der
        Quelle dann die neue oberste Karte (bzw. den leeren Platz) und
        deckt verdeckte Tableau-Karten auf — nicht erst beim Ablegen.
        """
        self.game.remove_cards(pile, cards)
        self.refresh_ui()
        # Schwebende Kopie(n) der gezogenen Karten, über allem anderen
        px = round(x * self._scale)
        py = round(y * self._scale)
        ghost = Gtk.Fixed()
        for index, seq_card in enumerate(cards):
            layer = CardWidget(seq_card, face_up=True)
            layer.set_scale(self._scale)
            ghost.put(layer, 0, round(index * FACE_UP_OFFSET * self._scale))
        self.board.put(ghost, px, py)
        self._drag = _DragState(
            ghost=ghost, pile=pile, cards=cards, base_x=x, base_y=y,
            last_px=px, last_py=py,
        )

    def _on_drag_update(self, _gesture, offset_x: float, offset_y: float) -> None:
        """Schwebekarte folgt dem Cursor (versetzt zur Ausgangsposition)."""
        if self._drag is None:
            return
        drag = self._drag
        px, py = self._drag_point(drag, offset_x, offset_y)
        if (px, py) == (drag.last_px, drag.last_py):
            return
        self.board.move(drag.ghost, px, py)
        drag.last_px = px
        drag.last_py = py

    def _drag_point(
            self, drag: _DragState, offset_x: float, offset_y: float
    ) -> tuple[int, int]:
        """Schwebekarten-Position (skaliert) zum gegebenen Drag-Offset."""
        return (
            round(drag.base_x * self._scale + offset_x),
            round(drag.base_y * self._scale + offset_y),
        )

    def _on_drag_end(self, _gesture, offset_x: float, offset_y: float) -> None:
        """Drag-Ende: regelkonform ablegen oder Karten zurücklegen."""
        drag = self._drag
        if drag is None:
            if self._stock_pressed:
                self._stock_pressed = False
                if math.hypot(offset_x, offset_y) <= STOCK_CLICK_THRESHOLD:
                    self.game.draw_from_stock()
                    self.refresh_ui()
            return
        # Maßgeblich ist die Endposition der Schwebekarte — die Karten
        # "hängen" optisch an dieser Position, nicht am Cursor
        drag.last_px, drag.last_py = self._drag_point(drag, offset_x, offset_y)
        target = self._drop_target_pile(drag)
        if target is not None and self.game.drop_cards(target, drag.cards):
            # Aufdeckung der Quellsäule erst jetzt: die Karten wurden
            # erfolgreich woanders abgelegt
            self.game.reveal_tableau_top(drag.pile)
        else:
            self.game.restore_cards(drag.pile, drag.cards)
        self._drag = None
        # Das Brett zeigt den neuen Zustand erst, wenn die Schwebekarten
        # an ihrer neuen Position angekommen sind — sie gleiten dorthin
        position = self._card_layout_position(drag.cards[0])
        if position is None:
            self._finish_drop()
            return
        self._start_glide(
            drag.ghost,
            drag.last_px, drag.last_py,
            round(position[0] * self._scale), round(position[1] * self._scale),
            on_done=self._finish_drop,
        )

    def _finish_drop(self) -> None:
        """Nach dem Gleiten: Brett an den Spielzustand anpassen, Gewinn prüfen."""
        self.refresh_ui()
        self._check_win()

    def _on_drag_cancel(self, _gesture, _sequence) -> None:
        """Abgebrochener Drag (z. B. durch System): Karte zurück, Brett neu."""
        if self._drag is not None:
            self.game.restore_cards(self._drag.pile, self._drag.cards)
            self.refresh_ui()

    # ------------------------------------------------------------------
    # Gleiten: Schwebekarten wandern sanft an ihre neue Position
    # ------------------------------------------------------------------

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

        Mit `self._glide_ms == 0` oder zusammenfallenden Positionen endet
        das Gleiten sofort (ohne Frame-Callback) — Tests nutzen das für
        ein deterministisches, synchrones Verhalten.
        """
        anim = _GlideAnim(
            ghost=ghost,
            from_px=from_px, from_py=from_py,
            to_px=to_px, to_py=to_py,
            start_us=0, tick_id=0,
            on_done=on_done,
        )
        self._glide = anim
        if (from_px, from_py) == (to_px, to_py) or self._glide_ms <= 0:
            self._end_glide()
            return
        anim.tick_id = self.board.add_tick_callback(self._on_glide_tick)

    def _on_glide_tick(self, _board, frame_clock) -> bool:
        """Frame-Callback: bewegt die Schwebekarte mit Ease-out aufs Ziel."""
        anim = self._glide
        if anim is None:
            return False
        now = frame_clock.get_frame_time()
        if anim.start_us == 0:
            anim.start_us = now  # erste Frame-Zeit ist der Startpunkt
        progress = (now - anim.start_us) / max(self._glide_ms * 1000, 1)
        if progress >= 1.0:
            self._end_glide()
            return False
        eased = 1.0 - (1.0 - progress) ** 3  # ease-out: sanftes Ankommen
        px = anim.from_px + (anim.to_px - anim.from_px) * eased
        py = anim.from_py + (anim.to_py - anim.from_py) * eased
        self.board.move(anim.ghost, round(px), round(py))
        return True

    def _end_glide(self) -> None:
        """Gleiten abschließen: Schwebekarte weg, Abschluss-Aktion ausführen."""
        anim = self._stop_glide()
        if anim is None:
            return
        if anim.ghost.get_parent() is not None:
            self.board.remove(anim.ghost)
        if anim.on_done is not None:
            anim.on_done()

    def _cancel_glide(self) -> None:
        """Gleiten ohne Abschluss-Aktion abbrechen (z. B. bei Neuaufbau)."""
        self._stop_glide()

    def _stop_glide(self) -> _GlideAnim | None:
        """Stoppt das laufende Gleiten und gibt es zurück (None: keines läuft)."""
        anim, self._glide = self._glide, None
        if anim is not None and anim.tick_id:
            self.board.remove_tick_callback(anim.tick_id)
        return anim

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
        hit = self._entry_at(x, y)
        if hit is None:
            return False
        _widget, wx, wy, pile = hit
        card = _widget.card
        if (card is None or not card.face_up
                or not isinstance(pile, (Waste, TableauPile))):
            return False
        cards = self.game.take_sequence(pile, card)
        if len(cards) != 1:
            return False  # Foundations nehmen nur einzelne Karten auf
        target = next(
            (f for f in self.game.foundations if self.game.can_drop(f, cards)),
            None,
        )
        if target is None:
            return False
        self.game.remove_cards(pile, cards)
        self.game.drop_cards(target, cards)
        # Aufdeckung der Quellsäule wie bei jedem erfolgreichen Ablegen
        self.game.reveal_tableau_top(pile)
        self.refresh_ui()
        # Karte gleitet als Schwebekarte von ihrer alten Position zur
        # Foundation; der Gewinn-Dialog wartet auf die Ankunft
        old_px = round(wx * self._scale)
        old_py = round(wy * self._scale)
        position = self._card_layout_position(cards[0])
        if position is None:
            self._check_win()
            return True
        ghost = CardWidget(cards[0], face_up=True)
        ghost.set_scale(self._scale)
        self.board.put(ghost, old_px, old_py)
        self._start_glide(
            ghost, old_px, old_py,
            round(position[0] * self._scale), round(position[1] * self._scale),
            on_done=self._check_win,
        )
        return True

    def _is_double_click(self, x: float, y: float) -> bool:
        """True, wenn dieser Press zeitlich und örtlich am vorigen hängt."""
        if self._last_press is None:
            return False
        last_time, last_x, last_y = self._last_press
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

    def _check_win(self) -> None:
        """Zeigt bei erfüllter Gewinnbedingung den Gewinn-Dialog."""
        if self.game.is_won and not self._win_dialog_open:
            self._win_dialog_open = True
            dialog = Adw.AlertDialog(
                heading="Gewonnen!",
                body="Alle 52 Karten liegen auf den Zielstapeln.",
            )
            dialog.add_response("again", "Neues Spiel")
            dialog.add_response("close", "Schließen")
            dialog.set_response_appearance("again", Adw.ResponseAppearance.SUGGESTED)
            dialog.connect("response", self._on_win_response)
            self._win_dialog = dialog
            dialog.present(self)

    def _on_win_response(self, _dialog, response: str) -> None:
        """Gewinn-Dialog: „Neues Spiel" startet eine neue Partie."""
        if response == "again":
            self.new_game()

    def _entry_at(
            self, px: float, py: float
    ) -> tuple[CardWidget, int, int, Pile] | None:
        """Oberstes Karten-Widget am Punkt (skalierte Board-Koordinaten)."""
        for widget, x, y, pile in reversed(self._entries):
            wx = round(x * self._scale)
            wy = round(y * self._scale)
            if (wx <= px < wx + round(CARD_WIDTH * self._scale)
                    and wy <= py < wy + round(CARD_HEIGHT * self._scale)):
                return widget, x, y, pile
        return None

    def _drop_target_pile(self, drag: _DragState) -> Pile | None:
        """Stapel, den die schwebenden Karten am meisten überdecken.

        Maßgeblich ist die optische Überlappung: Das Rechteck der
        schwebenden Kartenfolge wird mit dem sichtbar obersten Blatt
        jedes Stapels verglichen. Gewählt wird unter den regelkonformen
        Zielen (`Game.can_drop`) der Stapel mit der größten Überlap-
        pungsfläche — Karten landen so „magnetisch" auf dem Stapel, den
        sie überdecken, unabhängig von der genauen Cursor-Position.
        Der Quellstapel wird nie gewählt.
        """
        card_w = round(CARD_WIDTH * self._scale)
        card_h = round(CARD_HEIGHT * self._scale)
        gx, gy = drag.last_px, drag.last_py
        gw, gh = card_w, card_h
        if len(drag.cards) > 1:
            # Folgekarten ragen unterhalb des obersten Blatts heraus
            gh += round((len(drag.cards) - 1) * FACE_UP_OFFSET * self._scale)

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
            if not self.game.can_drop(pile, drag.cards):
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
    # Brett-Skalierung (Karten füllen das Fenster, skalieren mit)
    # ------------------------------------------------------------------

    def _on_window_map(self, *_args) -> None:
        """Fenster gemappt → Layout-Signal des Surfaces verbinden."""
        surface = self.get_surface()
        if surface is not None and not self._layout_connected:
            surface.connect("layout", self._on_surface_layout)
            self._layout_connected = True

    def _on_surface_layout(self, _surface, _width, _height) -> None:
        """Fensterlayout aktualisiert (z. B. nach Resize) → neu skalieren."""
        self._apply_scale()

    def _apply_scale(self, force: bool = False) -> None:
        """Berechnet den Brett-Maßstab und wendet ihn auf alle Karten an.

        Der Maßstab streckt den Brett-Grundriss auf den verfügbaren
        Spielfeldbereich; limitierend ist die Richtung, in der relativ
        zum Grundriss weniger Platz vorhanden ist (min-Fit, das
        Seitenverhältnis bleibt erhalten).
        """
        width = self.game_area.get_width()  # Inhalt ohne Margins
        height = self.game_area.get_height()
        if width <= 0 or height <= 0:
            return  # vor dem ersten echten Layout-Pass
        scale = min(width / BOARD_DESIGN_WIDTH, height / BOARD_DESIGN_HEIGHT)
        if not force and abs(scale - self._scale) < 1e-3:
            return  # Maßstab unverändert
        self._scale = scale
        for widget, x, y, _pile in self._entries:
            widget.set_scale(scale)
            self.board.move(widget, round(x * scale), round(y * scale))


def main() -> int:
    """Einstiegspunkt: gibt den Exit-Code der Anwendung zurück."""
    app = MyApp()
    return app.run()


if __name__ == "__main__":
    main()
