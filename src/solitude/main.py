#!/usr/bin/env python3
"""Hauptanwendung: GTK-4.0-Fenster mit Klondike-Darstellung.

Aufbau und Anzeige des Spielbretts; der Spielzustand liegt vollständig
in game.py. Das Fenster liest das Modell und rendert es per CardWidget
(card_widget.py).
"""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio

# Module: als installiertes Paket relativ, beim Skript-Start direkt
try:
    from .card_widget import CardWidget, CARD_HEIGHT, CARD_WIDTH
    from .game import Card, Game
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from card_widget import CardWidget, CARD_HEIGHT, CARD_WIDTH
    from game import Card, Game


# ---------------------------------------------------------------------------
# Spielfeld-Geometrie (klassisches Klondike-Layout)
# ---------------------------------------------------------------------------

COLUMN_GAP = 10                  # horizontale Lücke zwischen Spalten
COLUMN_PITCH = CARD_WIDTH + COLUMN_GAP   # Spaltenraster: Kartenbreite + Lücke
TABLEAU_TOP = CARD_HEIGHT + 16   # Y-Position der 7 Spielsäulen
FACE_DOWN_OFFSET = 12            # vertikaler Versatz verdeckter Karten
FACE_UP_OFFSET = 24              # vertikaler Versatz offener Karten

BOARD_MARGINS = 12               # Rand um das gesamte Layout
CONTROL_MARGINS = 6              # Rand um Kopfzeile und Spielfeld

MIN_WINDOW_WIDTH = 800           # Mindestfenstergröße (auch Default)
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
            "preferences": self.on_preferences_activate,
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
        """App-Action 'new-game': delegiert an das aktive Fenster."""
        if self.props.active_window:
            self.props.active_window.new_game()

    def on_about_activate(self, _action, _parameter) -> None:
        """Zeigt den About-Dialog."""
        about_dialog = Adw.AboutDialog()
        about_dialog.set_application_name("solitude")
        about_dialog.set_version("1.0.0")
        about_dialog.set_authors(["Your Name"])
        about_dialog.set_website("https://example.com")
        about_dialog.set_website_label("Website")
        about_dialog.present(self.props.active_window)

    def on_preferences_activate(self, _action, _parameter) -> None:
        """Zeigt den Einstellungen-Dialog (GSettings ab Iteration 7)."""
        prefs_window = Adw.PreferencesWindow()
        prefs_window.set_application(self)
        prefs_window.set_title("Einstellungen")
        prefs_window.present()


class MyWindow(Gtk.Window):
    """Hauptfenster: hält das Spielmodell und rendert es als Karten."""

    def __init__(self, application: Gtk.Application):
        super().__init__(application=application, title="solitude")
        self.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.set_size_request(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        self.game = Game()  # mischt und teilt klassisch aus
        self._scale = 1.0  # aktueller Brett-Maßstab
        # (CardWidget, Basis-X, Basis-Y) — Positionen in Brett-Grundriss
        self._entries: list[tuple[CardWidget, int, int]] = []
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
        self._clear_board()
        self._layout_top_row(self.game)
        self._layout_tableau(self.game)
        self._apply_scale(force=True)

    def _clear_board(self) -> None:
        """Entfernt alle Karten-Widgets (GTK 4: Kinder manuell iterieren)."""
        child = self.board.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.board.remove(child)
            child = next_child
        self._entries.clear()

    def _place_card(self, card: Card | None, x: int, y: int) -> None:
        """Setzt eine Karte (oder einen Leer-Platzhalter) aufs Brett."""
        widget = CardWidget(card, face_up=card.face_up if card else True)
        self.board.put(widget, x, y)
        self._entries.append((widget, x, y))

    def _layout_top_row(self, game: Game) -> None:
        """Obere Reihe: Stock links, Waste daneben, 4 Foundations rechts."""
        self._place_card(game.stock.top(), 0, 0)
        self._place_card(game.waste.top(), COLUMN_PITCH, 0)
        for index, foundation in enumerate(game.foundations):
            self._place_card(foundation.top(), (3 + index) * COLUMN_PITCH, 0)

    def _layout_tableau(self, game: Game) -> None:
        """7 Spielsäulen: Karten überlappen vertikal, oberste liegt auf."""
        for index, pile in enumerate(game.tableau):
            x = index * COLUMN_PITCH
            y = TABLEAU_TOP
            if pile.is_empty():
                self._place_card(None, x, y)
                continue
            for card in pile:
                self._place_card(card, x, y)
                y += FACE_UP_OFFSET if card.face_up else FACE_DOWN_OFFSET

    # ------------------------------------------------------------------
    # Öffentliche API / Signal-Handler
    # ------------------------------------------------------------------

    def new_game(self) -> None:
        """Startet ein neues Spiel und aktualisiert die Anzeige."""
        self.game.new_game()
        self.refresh_ui()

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
        width = self.game_area.get_width()   # Inhalt ohne Margins
        height = self.game_area.get_height()
        if width <= 0 or height <= 0:
            return  # vor dem ersten echten Layout-Pass
        scale = min(width / BOARD_DESIGN_WIDTH, height / BOARD_DESIGN_HEIGHT)
        if not force and abs(scale - self._scale) < 1e-3:
            return  # Maßstab unverändert
        self._scale = scale
        for widget, x, y in self._entries:
            widget.set_scale(scale)
            self.board.move(widget, round(x * scale), round(y * scale))


def main() -> int:
    """Einstiegspunkt: gibt den Exit-Code der Anwendung zurück."""
    app = MyApp()
    return app.run()


if __name__ == "__main__":
    main()
