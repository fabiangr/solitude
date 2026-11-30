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

COLUMN_PITCH = CARD_WIDTH + 10   # Spaltenraster: Kartenbreite + Lücke
TABLEAU_TOP = CARD_HEIGHT + 16   # Y-Position der 7 Spielsäulen
FACE_DOWN_OFFSET = 12            # vertikaler Versatz verdeckter Karten
FACE_UP_OFFSET = 24              # vertikaler Versatz offener Karten

BOARD_MARGINS = 12               # Rand um das gesamte Layout
CONTROL_MARGINS = 6              # Rand um Kopfzeile und Spielfeld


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
        self.set_default_size(800, 600)

        self.game = Game()  # mischt und teilt klassisch aus
        self.setup_ui()
        self.refresh_ui()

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
        return game_area

    # ------------------------------------------------------------------
    # Darstellung (liest ausschließlich den Zustand aus game.py)
    # ------------------------------------------------------------------

    def refresh_ui(self) -> None:
        """Baut das Spielbrett anhand des Spielmodells neu auf."""
        self._clear_board()
        self._layout_top_row(self.game)
        self._layout_tableau(self.game)

    def _clear_board(self) -> None:
        """Entfernt alle Karten-Widgets (GTK 4: Kinder manuell iterieren)."""
        child = self.board.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.board.remove(child)
            child = next_child

    def _place_card(self, card: Card | None, x: int, y: int) -> None:
        """Setzt eine Karte (oder einen Leer-Platzhalter) aufs Brett."""
        widget = CardWidget(card, face_up=card.face_up if card else True)
        self.board.put(widget, x, y)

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


def main() -> int:
    """Einstiegspunkt: gibt den Exit-Code der Anwendung zurück."""
    app = MyApp()
    return app.run()


if __name__ == "__main__":
    main()
