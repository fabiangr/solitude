#!/usr/bin/env python3
"""Main application entry point for a GTK 4.0 GNOME desktop application."""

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

class MyApp(Adw.Application):
    """The main application class."""

    def __init__(self):
        super().__init__(
            application_id="com.example.solitude",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )

        # Connect signals
        self.connect("activate", lambda *w: self.on_activate())
        self.connect("startup", lambda *w: self.on_startup())
        self.connect("shutdown", lambda *w: self.on_shutdown())

    def on_startup(self):
        """Called on application startup - build actions and menus."""
        # About action
        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self.on_about_activate)
        self.add_action(about_action)

        # Preferences action
        prefs_action = Gio.SimpleAction.new("preferences", None)
        prefs_action.connect("activate", self.on_preferences_activate)
        self.add_action(prefs_action)

        # New game action
        new_game_action = Gio.SimpleAction.new("new-game", None)
        new_game_action.connect("activate", self.on_new_game_activate)
        self.add_action(new_game_action)

        # Tastenkürzel für 'Neu' (GNOME-Pattern: Actions + Accels)
        self.set_accels_for_action("app.new-game", ["<primary>N"])

    def on_activate(self):
        """Called when application is activated - create the main window."""
        win = self.props.active_window
        if not win:
            win = MyWindow(application=self)
            win.present()

    def on_new_game_activate(self, widget, data=None):
        """App-Action 'new-game': delegiert an das aktive Fenster."""
        if self.props.active_window:
            self.props.active_window.new_game()

    def on_about_activate(self, widget, data=None):
        """Show the about dialog."""
        about_dialog = Adw.AboutDialog()
        about_dialog.set_application_name("solitude")
        about_dialog.set_version("1.0.0")
        about_dialog.set_authors(["Your Name"])
        about_dialog.set_website("https://example.com")
        about_dialog.set_website_label("Website")
        about_dialog.present(self.props.active_window)

    def on_preferences_activate(self, widget, data=None):
        """Open preferences dialog using GSettings."""
        # Create a simple preferences window
        prefs_window = Adw.PreferencesWindow()
        prefs_window.set_application(self)
        prefs_window.set_title("Einstellungen")
        prefs_window.present()

    def on_shutdown(self):
        """Called on application shutdown."""
        pass



class MyWindow(Gtk.Window):
    """The main application window for solitude."""

    def __init__(self, application):
        super().__init__(application=application, title="solitude")
        self.set_default_size(800, 600)

        # Spielmodell (Iteration 5): Stock, Waste, Foundations, Tableau
        self.game: "Game | None" = None

        # Set up the user interface
        self.setup_ui()

        # Start a new game automatically
        self.new_game()

    def setup_ui(self):
        """Set up the user interface."""
        # Main vertical box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        self.set_child(box)

        # Header bar
        header_bar = Adw.HeaderBar()
        header_bar.set_title_widget(Gtk.Label(label="solitude"))
        self.set_titlebar(header_bar)

        # Toolbar box (New Game button + other future actions)
        toolbar_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar_box.set_margin_top(6)
        toolbar_box.set_margin_bottom(6)
        toolbar_box.set_margin_start(6)
        toolbar_box.set_margin_end(6)
        box.append(toolbar_box)

        # New game button – löst die App-Action 'new-game' aus (GNOME-Pattern)
        new_button = Gtk.Button(label="Neu")
        new_button.set_action_name("app.new-game")
        toolbar_box.append(new_button)

        # Spielfeld: Karten fest positioniert (Gtk.Fixed) in einem
        # Scrollbereich, damit auch kleine Fenster nichts abschneiden.
        self.board = Gtk.Fixed()
        self.game_area = Gtk.ScrolledWindow()
        self.game_area.set_policy(
            Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC
        )
        self.game_area.set_child(self.board)
        self.game_area.set_vexpand(True)
        self.game_area.set_margin_top(6)
        self.game_area.set_margin_bottom(6)
        box.append(self.game_area)

        # Placeholder label until cards are rendered
        self.placeholder = Gtk.Label(
            label="Neues Spiel starten (Neu-Button)"
        )
        self.placeholder.set_visible(True)
        box.append(self.placeholder)

    # ------------------------------------------------------------------
    # Darstellung (liest ausschließlich den Zustand aus game.py)
    # ------------------------------------------------------------------

    def _place_card(self, card: "Card | None", x: int, y: int) -> None:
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
            for card in pile.cards:
                self._place_card(card, x, y)
                y += FACE_UP_OFFSET if card.face_up else FACE_DOWN_OFFSET

    def refresh_ui(self):
        """Baut das Spielbrett anhand des Spielmodells neu auf."""
        # Alte Karten-Widgets entfernen (GTK 4: Kinder manuell iterieren)
        child = self.board.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.board.remove(child)
            child = next_child

        game = self.game
        if game is None:
            self.placeholder.set_visible(True)
            self.placeholder.set_label("Neues Spiel starten (Neu-Button)")
            return

        self.placeholder.set_visible(False)
        self._layout_top_row(game)
        self._layout_tableau(game)

    # ------------------------------------------------------------------
    # Öffentliche API / Signal-Handler
    # ------------------------------------------------------------------

    def new_game(self):
        """Startet ein neues Spiel und aktualisiert die Anzeige."""
        if self.game is None:
            self.game = Game()  # legt den Zustand an und teilt klassisch aus
        else:
            self.game.new_game()
        self.refresh_ui()


def main():
    """Main entry point. Gibt den Exit-Code der Anwendung zurück."""
    app = MyApp()
    return app.run()

if __name__ == "__main__":
    main()
