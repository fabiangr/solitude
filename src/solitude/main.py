#!/usr/bin/env python3
"""Main application entry point for a GTK 4.0 GNOME desktop application."""

import gi
import random

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio, Gdk
import os

# ---------------------------------------------------------------------------
# Card and Deck data models
# ---------------------------------------------------------------------------

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

class Card:
    """Represents a single playing card with a suit and rank."""

    def __init__(self, suit: str, rank: str):
        self.suit = suit
        self.rank = rank
        self.ident = f"{rank}{suit}"

    def __repr__(self):
        return self.ident

    def __str__(self):
        return self.ident

    @property
    def color(self) -> str:
        return "red" if self.suit in ("♥", "♦") else "black"


class Deck:
    """Represents a standard 52-card deck that can be shuffled and dealt."""

    def __init__(self):
        self.cards: list[Card] = []
        self._build()

    def _build(self):
        self.cards = [Card(suit, rank) for suit in SUITS for rank in RANKS]

    def shuffle(self):
        random.shuffle(self.cards)

    def deal(self, n: int = 1) -> list[Card]:
        if n > len(self.cards):
            raise ValueError("Not enough cards in the deck")
        return [self.cards.pop() for _ in range(n)]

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

        # Game state – shared across the window
        self.deck: "Deck | None" = None
        self.tableau: list[list[Card]] = [[] for _ in range(7)]

    def on_startup(self):
        """Called on application startup - build actions and menus."""
        # Load custom CSS for card styling
        css_provider = Gtk.CssProvider()
        css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets.css')
        if os.path.exists(css_path):
            css_provider.load_from_path(css_path)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_USER
        )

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

    def on_activate(self):
        """Called when application is activated - create the main window."""
        win = self.props.active_window
        if not win:
            win = MyWindow(application=self)
            win.present()

    def on_new_game_activate(self, widget, data=None):
        """Start a new game – build/shuffle the deck and deal the tableau."""
        self._new_game()
        # Notify the window to refresh its UI
        if self.props.active_window:
            self.props.active_window.refresh_ui()

    def on_about_activate(self, widget, data=None):
        """Show the about dialog."""
        about_dialog = Adw.AboutDialog()
        about_dialog.set_application_name("solitude")
        about_dialog.set_version("1.0.0")
        about_dialog.set_authors(["Your Name"])
        about_dialog.set_website("https://example.com", "Website")
        about_dialog.present()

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

        # Game model
        self.deck: "Deck | None" = None
        self.tableau: list[list[Card]] = [[] for _ in range(7)]

        # Set up the user interface
        self.setup_ui()

        # Start a new game automatically
        self._new_game()
        self.refresh_ui()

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
        header_bar.set_title_widget(Gtk.Label(label="Solitaire"))
        self.set_titlebar(header_bar)

        # Toolbar box (New Game button + other future actions)
        toolbar_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar_box.set_margin_top(6)
        toolbar_box.set_margin_bottom(6)
        toolbar_box.set_margin_start(6)
        toolbar_box.set_margin_end(6)
        box.append(toolbar_box)

        # New game button
        new_button = Gtk.Button(label="Neu")
        new_button.connect("clicked", self.on_new_activate)
        toolbar_box.append(new_button)

        # Game area – will hold the tableau piles
        self.game_area = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=8
        )
        self.game_area.set_margin_top(6)
        self.game_area.set_margin_bottom(6)
        box.append(self.game_area)

        # Placeholder label until cards are rendered
        self.placeholder = Gtk.Label(
            label="Neues Spiel starten (Neu-Button)"
        )
        self.placeholder.set_visible(True)
        box.append(self.placeholder)

        # Internal flag to hide placeholder once cards are shown
        self._cards_shown = False

    # ------------------------------------------------------------------
    # Game logic
    # ------------------------------------------------------------------

    def _new_game(self):
        """Build a fresh deck, shuffle it, and deal the tableau."""
        self.deck = Deck()
        self.deck.shuffle()

        # Deal the classic solitaire tableau:
        #   Pile 1 gets 1 card, pile 2 gets 2 cards, …, pile 7 gets 7 cards.
        #   The top card of each pile is face-up, the rest are face-down.
        for pile_index in range(7):
            # Number of cards in this pile = pile_index + 1
            count = pile_index + 1
            dealt = self.deck.deal(count)
            # All cards except the last are face-down (we just store them;
            # a full UI would render a back image). The last card is face-up.
            face_down = dealt[:-1]
            face_up = [dealt[-1]] if dealt else []
            self.tableau[pile_index] = face_down + face_up

    def refresh_ui(self):
        """Clear and rebuild the card display in the game area."""
        # Remove old card widgets (GTK 4: no get_children(), iterate manually)
        child = self.game_area.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.game_area.remove(child)
            child = next_child

        # If there are no cards (should not happen), show placeholder
        if not any(self.tableau):
            self.placeholder.set_visible(True)
            self.placeholder.set_label("Neues Spiel starten (Neu-Button)")
            self._cards_shown = False
            return

        self.placeholder.set_visible(False)
        self._cards_shown = True

        # Display each tableau pile as a horizontal row of cards
        for pile_index, pile in enumerate(self.tableau):
            pile_box = Gtk.Box(
                orientation=Gtk.Orientation.HORIZONTAL, spacing=4
            )
            pile_box.set_name(f"pile-{pile_index}")  # for CSS styling

            for card in pile:
                # Simple label representation: "A♠", "K♥", etc.
                # In a production app you would use Gtk.Image with card graphics
                # stored in GResource, or render Cairo vectors.
                label = Gtk.Label(label=str(card))
                # Make the label look like a card with appropriate styling
                label.add_css_class("card-label")
                # Add frame class
                label.add_css_class("card-frame")
                # Set suit text color
                if card.color == "red":
                    label.set_css_classes(["red-suit"])
                else:
                    label.set_css_classes(["black-suit"])
                # Force style update and redraw
                label.queue_draw()
                pile_box.append(label)

            self.game_area.append(pile_box)

    # ------------------------------------------------------------------
    # Signal handlers
    # ------------------------------------------------------------------

    def on_new_activate(self, widget, data=None):
        """Handle Neu button – start a new game."""
        self._new_game()
        self.refresh_ui()


def main():
    """Main entry point."""
    app = MyApp()
    app.run()

if __name__ == "__main__":
    main()
