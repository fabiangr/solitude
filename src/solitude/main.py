#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Hauptanwendung: GTK-4.0-Fenster mit Klondike-Darstellung.

Aufbau und Anzeige des Spielbretts; der Spielzustand liegt vollständig
in game.py. Das Fenster liest das Modell und rendert es per CardWidget
(card_widget.py); Gesten und Züge steuert der DragController (drag.py).
"""

import sys
from pathlib import Path

if __package__ in (None, ""):
    # Direkter Skript-Start (python src/solitude/main.py): Paketkontext
    # herstellen, damit die relativen Importe greifen (PEP 366). Der
    # kanonische Start bleibt `python -m solitude.main` (siehe README).
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "solitude"

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gdk, Gtk, Adw, Gio  # noqa: E402  (require_version geht voraus)

# Module: ein Importstil — Start über `python -m solitude.main` (siehe README)
from .app_info import APP_DEVELOPER, APP_ID, APP_NAME, APP_VERSION, APP_WEBSITE
from .board_layout import (
    BOARD_MARGINS,
    BOARD_PADDING,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
)
from .board_view import BoardView
from .dev_checkout import checkout_root
from .drag import DragController
from .game import Game
from .settings import (
    KEY_ANIMATE_MOVES,
    KEY_CONFIRM_NEW_GAME,
    Preferences,
    prepare_dev_schema,
)
from . import design, i18n
from .i18n import _

# ---------------------------------------------------------------------------
# Dialog-Konstanten
# ---------------------------------------------------------------------------

# Response-IDs der Adwaita-Dialoge (Vertrag mit add_response/response-Signal)
CONFIRM_RESPONSE_YES = "ja"
CONFIRM_RESPONSE_NO = "nein"
WIN_RESPONSE_NEW_GAME = "again"
WIN_RESPONSE_CLOSE = "close"


def _set_margins(widget: Gtk.Widget, margin: int) -> None:
    """Setzt identische Ränder an allen vier Seiten."""
    widget.set_margin_top(margin)
    widget.set_margin_bottom(margin)
    widget.set_margin_start(margin)
    widget.set_margin_end(margin)


_css_provider: Gtk.CssProvider | None = None


def design_css_provider(dark: bool) -> Gtk.CssProvider:
    """Eine CSS-Quelle pro Anzeige für die Design-Flächen.

    Ein Provider pro Anzeige statt pro Fenster: mehrfach registrierte
    Provider stapelten dieselben Regeln übereinander (Tests bauen viele
    Fenster). Der Inhalt wird bei jedem Theme-Wechsel neu geladen.
    """
    global _css_provider
    if _css_provider is None:
        _css_provider = Gtk.CssProvider()
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display,
                _css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
    _css_provider.load_from_string(design.board_css(dark))
    return _css_provider


class SolitudeApp(Adw.Application):
    """Hauptanwendung: hält die App-Actions, aber keinen Spielzustand."""

    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self._dev_icons_registered = False  # Dev-Icon-Pfad einmalig registrieren
        self.connect("activate", self.on_activate)
        self.connect("startup", self.on_startup)

    def on_startup(self, _application) -> None:
        """Legt App-Actions und Tastenkürzel an (GNOME-Pattern: Actions + Accels)."""
        actions = {
            "about": self.on_about_activate,
            "new-game": self.on_new_game_activate,
            "preferences": self.on_preferences_activate,
        }
        for name, handler in actions.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)

        self.set_accels_for_action("app.new-game", ["<primary>N"])
        self.set_accels_for_action("app.preferences", ["<primary>comma"])

    def on_activate(self, _application) -> None:
        """Erzeugt das Hauptfenster (falls noch nicht vorhanden)."""
        self._register_dev_icons()
        win = self.props.active_window
        if not win:
            win = MainWindow(application=self)
            win.present()

    def _register_dev_icons(self) -> None:
        """Start aus dem Checkout: App-Icon aus data/ auffindbar machen.

        Installiert liegt das Icon unter share/icons/hicolor; ohne Meson-
        Installation kennt Gtk.IconTheme es nicht — der Info-Dialog bliebe
        dann ohne Bild. Im Checkout (dev_checkout) kommt data/icons
        einmalig VOR die bestehenden Suchpfade — eine Ergänzung wie beim
        Schema-Fallback in settings.py, kein Ersatz für die Installation.
        Der Vorrang ist Absicht: Sonst gewinnt eine ältere Installation
        (z. B. der Flatpak-Export in XDG_DATA_DIRS) und der Info-Dialog
        zeigte beim Entwickeln das alte Icon.
        """
        if self._dev_icons_registered:
            return
        self._dev_icons_registered = True
        root = checkout_root()
        if root is None:
            return  # installiertes Paket — Icon kommt aus der System-Quelle
        icons_dir = root / "data" / "icons"
        if not icons_dir.is_dir():
            return
        display = Gdk.Display.get_default()
        if display is None:
            return
        theme = Gtk.IconTheme.get_for_display(display)
        search_path = [str(icons_dir)]
        search_path += [path for path in theme.get_search_path() if path != str(icons_dir)]
        theme.set_search_path(search_path)

    # ------------------------------------------------------------------
    # Action-Handler (Signatur: SimpleAction.activate → action, parameter)
    # ------------------------------------------------------------------

    def on_new_game_activate(self, _action, _parameter) -> None:
        """App-Action 'new-game': Rückfrage zeigen, dann neue Partie."""
        if self.props.active_window:
            self.props.active_window.confirm_new_game()

    def on_preferences_activate(self, _action, _parameter) -> None:
        """App-Action 'preferences': Präferenzen-Dialog des Fensters zeigen."""
        if self.props.active_window:
            self.props.active_window.show_preferences()

    def on_about_activate(self, _action, _parameter) -> None:
        """Zeigt den Info-Dialog."""
        self._build_about_dialog().present(self.props.active_window)

    def _build_about_dialog(self) -> Adw.AboutDialog:
        """Info-Dialog: App-Identität inklusive App-Icon, alles auf einer Seite.

        Entwickler per developer-name — erscheint auf der Hauptseite unterm
        Namen; set_developers würde stattdessen eine Mitwirkenden-Unterseite
        erzeugen. Die Website erscheint ebenfalls auf der Hauptseite, solange
        die Detailseite leer bleibt — deshalb hier bewusst kein add_link.
        """
        dialog = Adw.AboutDialog()
        dialog.set_application_name(APP_NAME)
        dialog.set_application_icon(APP_ID)
        dialog.set_developer_name(APP_DEVELOPER)
        dialog.set_version(APP_VERSION)
        dialog.set_website(APP_WEBSITE)
        return dialog


class MainWindow(Gtk.Window):
    """Hauptfenster: hält das Spielmodell und rendert es als Karten."""

    def __init__(self, application: Gtk.Application):
        super().__init__(application=application, title=APP_NAME)
        # Mindestgröße erzwingen (darunter nicht spielbar); das Brett
        # behält seine Größe, sitzt oben bündig und ist horizontal zentriert.
        self.set_size_request(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        # Präferenzen laden; gespeicherte Fenstergröße wiederherstellen
        # (set_size_request hält zugleich das Minimum)
        self._prefs = Preferences.load()
        self.set_default_size(*self._prefs.window_size)

        self.game = Game()  # mischt und teilt klassisch aus
        self._win_dialog_open = False
        self._win_dialog = None
        self._confirm_dialog = None  # Rückfrage vor „Neu“
        self._preferences_dialog = None  # Präferenzen-Dialog (eine Instanz)
        self._preference_rows: dict[str, Adw.SwitchRow] = {}
        self._layout_connected = False
        # System-Theme: Hell/Dunkel-Wechsel zieht Palette und CSS nach
        self._style_manager = Adw.StyleManager.get_default()
        self._style_manager.connect("notify::dark", self._on_theme_changed)
        self.setup_ui()
        self.refresh_ui()
        # Fenster-Größenänderungen → Brett neu zentrieren/umbrechen: das
        # layout-Signal des Fenstersurface feuert bei jedem Layout-Durchlauf,
        # u. a. nach Größenänderung (notify::allocation feuert in GTK4
        # bei dynamischen Größenänderungen nicht zuverlässig).
        self.connect("map", self._on_window_map)
        self.connect("close-request", self._on_close_request)

    # ------------------------------------------------------------------
    # UI-Aufbau
    # ------------------------------------------------------------------

    def setup_ui(self) -> None:
        """Baut Kopfzeile und Spielfeld auf (HIG: Fensteraktionen oben)."""
        # Theme-Variante einmal bestimmen: CSS und Kartenpalette hängen daran
        self._dark = Adw.StyleManager.get_default().get_dark()
        design_css_provider(self._dark)

        # Kopfzeile: Primäraktion links, Überlaufmenü rechts, Titel mittig.
        # Die Aktion „Neu“ gehört als Fensteraktion in die Kopfzeile — eine
        # eigene Knopfzeile über dem Brett wäre zusätzliche Chrome.
        header_bar = Adw.HeaderBar()
        header_bar.pack_start(self._build_new_game_button())
        header_bar.pack_end(self._build_primary_menu_button())
        self.set_titlebar(header_bar)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        _set_margins(box, BOARD_MARGINS)
        box.append(self._build_board())
        self.set_child(box)

    @staticmethod
    def _build_new_game_button() -> Gtk.Button:
        """Primäraktion „Neues Spiel“, gebunden an die App-Action (Strg+N)."""
        new_button = Gtk.Button(label=_("New Game"))
        # GNOME-Pattern: Button löst die App-Action aus statt eines Signals
        new_button.set_action_name("app.new-game")
        new_button.set_tooltip_text(_("Start a new game (Ctrl+N)"))
        return new_button

    @staticmethod
    def _build_primary_menu_button() -> Gtk.MenuButton:
        """Primär-Menü (Hamburger) mit den App-Actions — HIG-üblich oben rechts."""
        menu = Gio.Menu()
        menu.append(_("New Game"), "app.new-game")
        section = Gio.Menu()
        section.append(_("Preferences"), "app.preferences")
        section.append(_("About"), "app.about")
        menu.append_section(None, section)

        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_button.set_menu_model(menu)
        menu_button.set_primary(True)
        return menu_button

    def _build_board(self) -> Gtk.Widget:
        """Spielfeld: BoardView auf der abgerundeten Spielfeld-Fläche."""
        self.board = BoardView()
        self.board.set_palette(design.palette_for_dark(self._dark))
        # Zug-Steuerung (drag.py): Gesten, Klicks und Gleiten des Bretts
        self.drag = DragController(self, self.board, self.game)
        # Drag & Drop: Gestur am Brett — Events auf Karten "bubbeln" hoch;
        # die Verkabelung überlebt so jeden Neuaufbau via refresh_ui()
        gesture = Gtk.GestureDrag()
        gesture.set_button(1)  # nur primäre Taste bzw. Touch
        gesture.connect("drag-begin", self.drag.on_begin)
        gesture.connect("drag-update", self.drag.on_update)
        gesture.connect("drag-end", self.drag.on_end)
        gesture.connect("cancel", self.drag.on_cancel)
        self.board.add_controller(gesture)
        game_area = Gtk.ScrolledWindow()
        game_area.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.EXTERNAL)
        game_area.set_child(self.board)
        game_area.set_vexpand(True)
        game_area.set_hexpand(True)
        _set_margins(game_area, BOARD_PADDING)
        self._viewport = game_area.get_child()  # Viewport: clippt Überlauf
        self.game_area = game_area

        # Fläche („Bühne“) um das Spielfeld: Farbe und Radius kommen aus
        # design.py; overflow:hidden hält die Karten in den runden Ecken
        frame = Gtk.Box()
        frame.add_css_class("board-frame")
        frame.set_overflow(Gtk.Overflow.HIDDEN)
        frame.set_vexpand(True)
        frame.append(game_area)
        self.board_frame = frame
        return frame

    # ------------------------------------------------------------------
    # Darstellung (liest ausschließlich den Zustand aus game.py)
    # ------------------------------------------------------------------

    def refresh_ui(self) -> None:
        """Baut das Spielbrett anhand des Spielmodells neu auf."""
        self.drag.discard()  # laufendes Gleiten/Drag verwerfen
        self.board.rebuild(self.game)
        self.board.rescale(
            self._viewport.get_width(), self._viewport.get_height(), force=True
        )

    def _on_theme_changed(self, *_args) -> None:
        """System-Theme gewechselt: CSS der Bühne und Kartenpalette nachziehen.

        Die Karten bleiben Papier; nur Bühne, leere Plätze und Kartenrücken
        wechseln — ein Neuaufbau des Bretts ist dafür nicht nötig.
        """
        self._dark = self._style_manager.get_dark()
        design_css_provider(self._dark)
        self.board.set_palette(design.palette_for_dark(self._dark))

    # ------------------------------------------------------------------
    # Öffentliche API / Signal-Handler
    # ------------------------------------------------------------------

    def confirm_new_game(self) -> None:
        """Neue Partie: je Einstellung vorher nachfragen, sonst direkt starten."""
        if not self._prefs.confirm_new_game:
            self.new_game()
            return
        dialog = Adw.AlertDialog(
            heading=_("Start a new game?"),
            body=_("The current game will be lost."),
        )
        dialog.add_response(CONFIRM_RESPONSE_YES, _("Yes"))
        dialog.add_response(CONFIRM_RESPONSE_NO, _("No"))
        dialog.set_response_appearance(
            CONFIRM_RESPONSE_YES, Adw.ResponseAppearance.SUGGESTED
        )
        dialog.set_close_response(CONFIRM_RESPONSE_NO)  # Esc zählt als „Nein“
        dialog.connect("response", self._on_confirm_new_game_response)
        self._confirm_dialog = dialog
        dialog.present(self)

    def _on_confirm_new_game_response(self, _dialog, response: str) -> None:
        """Rückfrage-Dialog: „Ja“ startet die neue Partie, sonst nichts."""
        self._confirm_dialog = None
        if response == CONFIRM_RESPONSE_YES:
            self.new_game()

    def new_game(self) -> None:
        """Startet ein neues Spiel und aktualisiert die Anzeige."""
        self.game.new_game()
        self._win_dialog_open = False
        self._win_dialog = None
        self.refresh_ui()

    # ------------------------------------------------------------------
    # Einstellungen: Fenstergröße merken, Präferenzen-Dialog
    # ------------------------------------------------------------------

    def _on_close_request(self, _window) -> bool:
        """Fenstergröße sichern; Rückgabe False lässt das Schließen zu."""
        self._prefs.save_window_size(self.get_width(), self.get_height())
        return False

    def show_preferences(self) -> None:
        """Präferenzen-Dialog zeigen: Schalter an GSettings gebunden.

        Adw.PreferencesDialog (AdwDialog-basiert) statt des seit
        libadwaita 1.6 veralteten Adw.PreferencesWindow: Er wird wie
        ein Dialog über dem Hauptfenster präsentiert und ist immer modal.
        """
        if self._preferences_dialog is not None:
            self._preferences_dialog.present(self)
            return
        dialog = Adw.PreferencesDialog()
        dialog.set_search_enabled(False)
        dialog.add(self._build_preferences_page())
        # AdwDialog kennt kein close-request; "closed" feuert nach dem Schließen
        dialog.connect("closed", self._on_preferences_dialog_closed)
        self._preferences_dialog = dialog
        dialog.present(self)

    def _build_preferences_page(self) -> Adw.PreferencesPage:
        """Seite 'Allgemein' mit den Verhaltens-Schaltern."""
        row_animate = Adw.SwitchRow(
            title=_("Animate card movement"),
            subtitle=_("Cards glide to their new position when played"),
        )
        row_confirm = Adw.SwitchRow(
            title=_("Ask before starting a new game"),
            subtitle=_("Ask before discarding a running game"),
        )
        self._prefs.bind_switch(KEY_ANIMATE_MOVES, row_animate)
        self._prefs.bind_switch(KEY_CONFIRM_NEW_GAME, row_confirm)
        self._preference_rows = {
            KEY_ANIMATE_MOVES: row_animate,
            KEY_CONFIRM_NEW_GAME: row_confirm,
        }

        group = Adw.PreferencesGroup(title=_("Game"))
        group.add(row_animate)
        group.add(row_confirm)
        page = Adw.PreferencesPage(title=_("General"))
        page.add(group)
        return page

    def _on_preferences_dialog_closed(self, _dialog) -> None:
        """Präferenzen-Dialog schließt → Referenz lösen."""
        self._preferences_dialog = None

    # ------------------------------------------------------------------
    # Zug-Abschluss und Gewinn (Gesten & Gleiten: drag.py)
    # ------------------------------------------------------------------

    def _finish_drop(self) -> None:
        """Nach dem Gleiten: Brett an den Spielzustand anpassen, Gewinn prüfen."""
        self.refresh_ui()
        self._check_win()

    def _check_win(self) -> None:
        """Zeigt bei erfüllter Gewinnbedingung den Gewinn-Dialog."""
        if self.game.is_won and not self._win_dialog_open:
            self._win_dialog_open = True
            dialog = Adw.AlertDialog(
                heading=_("You won!"),
                body=_("All 52 cards are on the foundations."),
            )
            dialog.add_response(WIN_RESPONSE_NEW_GAME, _("New Game"))
            dialog.add_response(WIN_RESPONSE_CLOSE, _("Close"))
            dialog.set_response_appearance(
                WIN_RESPONSE_NEW_GAME, Adw.ResponseAppearance.SUGGESTED
            )
            dialog.connect("response", self._on_win_response)
            self._win_dialog = dialog
            dialog.present(self)

    def _on_win_response(self, _dialog, response: str) -> None:
        """Gewinn-Dialog: „Neues Spiel" startet eine neue Partie."""
        if response == WIN_RESPONSE_NEW_GAME:
            self.new_game()

    # ------------------------------------------------------------------
    # Brett-Platzierung (feste Kartengröße, oben bündig, horizontal zentriert)
    # ------------------------------------------------------------------

    def _on_window_map(self, *_args) -> None:
        """Fenster gemappt → Layout-Signal des Surfaces verbinden."""
        surface = self.get_surface()
        if surface is not None and not self._layout_connected:
            surface.connect("layout", self._on_surface_layout)
            self._layout_connected = True

    def _on_surface_layout(self, _surface, _width, _height) -> None:
        """Fensterlayout aktualisiert (z. B. nach Resize) → Brett neu platzieren."""
        self.board.rescale(self._viewport.get_width(), self._viewport.get_height())


def main() -> int:
    """Einstiegspunkt: gibt den Exit-Code der Anwendung zurück."""
    i18n.install()  # Sprache/Textdomain binden — vor dem Bau der Oberfläche
    prepare_dev_schema()  # Checkout-Start: Schema aus data/ bereitstellen
    app = SolitudeApp()
    return app.run()


if __name__ == "__main__":
    main()
