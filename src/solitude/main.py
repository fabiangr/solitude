#!/usr/bin/env python3
"""Hauptanwendung: GTK-4.0-Fenster mit Klondike-Darstellung.

Aufbau und Anzeige des Spielbretts; der Spielzustand liegt vollständig
in game.py. Das Fenster liest das Modell und rendert es per CardWidget
(card_widget.py).
"""

import math
import time
from collections.abc import Callable
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gdk, Gtk, Adw, Gio  # noqa: E402  (require_version geht voraus)

# Module: als installiertes Paket relativ, beim Skript-Start direkt
try:
    from .app_info import APP_DEVELOPER, APP_ID, APP_NAME, APP_VERSION, APP_WEBSITE
    from .board_layout import FACE_UP_OFFSET, pile_offsets
    from .card_widget import CARD_HEIGHT, CARD_WIDTH
    from .board_view import BoardView, DragState
    from .game import Card, Game, Pile, TableauPile, Waste
    from .glide import Glide
    from .settings import (
        KEY_ANIMATE_MOVES,
        KEY_CONFIRM_NEW_GAME,
        Preferences,
    )
    from . import design
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from app_info import APP_DEVELOPER, APP_ID, APP_NAME, APP_VERSION, APP_WEBSITE
    from board_layout import FACE_UP_OFFSET, pile_offsets
    from card_widget import CARD_HEIGHT, CARD_WIDTH
    from board_view import BoardView, DragState
    from game import Card, Game, Pile, TableauPile, Waste
    from glide import Glide
    from settings import (
        KEY_ANIMATE_MOVES,
        KEY_CONFIRM_NEW_GAME,
        Preferences,
    )
    import design

# ---------------------------------------------------------------------------
# Fenster-Chrome und Interaktions-Konstanten (Brett-Geometrie: board_layout)
# ---------------------------------------------------------------------------

BOARD_MARGINS = 12  # Rand um das gesamte Layout
BOARD_PADDING = 16  # Innenabstand der Spielfeld-Fläche zu den Karten

STOCK_CLICK_THRESHOLD = 8  # max. Bewegung, die noch als Stock-Klick zählt
DOUBLE_CLICK_DISTANCE = 5  # max. Abstand zweier Presses eines Doppelklicks
DOUBLE_CLICK_TIME_MS = 400  # Fallback, falls Gtk.Settings nicht abfragbar
DROP_GLIDE_SPEED_PX_S = 1500  # Geschwindigkeit, mit der Karten zum Ziel gleiten

# Mindestfenstergröße (auch Default): Darunter bleibt das Spiel nicht
# spielbar. Die Karten haben mit CARD_SCALE eine feste Größe; das Brett
# sitzt oben bündig und wird horizontal zentriert.
MIN_WINDOW_WIDTH = 800
MIN_WINDOW_HEIGHT = 600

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
        """Direkter Skript-Start: App-Icon aus dem Checkout auffindbar machen.

        Installiert liegt das Icon unter share/icons/hicolor; ohne Meson-
        Installation kennt Gtk.IconTheme es nicht — der Info-Dialog bliebe
        dann ohne Bild. Liegt data/icons im Projekt-Checkout, kommt der
        Pfad einmalig VOR die bestehenden Suchpfade — eine Ergänzung wie
        beim Schema-Fallback in settings.py, kein Ersatz für die
        Installation. Der Vorrang ist Absicht: Sonst gewinnt eine ältere
        Installation (z. B. der Flatpak-Export in XDG_DATA_DIRS) und der
        Info-Dialog zeigte beim Entwickeln das alte Icon.
        """
        if self._dev_icons_registered:
            return
        self._dev_icons_registered = True
        module_path = Path(__file__).resolve()
        if module_path.parents[1].name != "src":
            return  # installiertes Paket — Icon kommt aus der System-Quelle
        icons_dir = module_path.parents[2] / "data" / "icons"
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
        self._drag: DragState | None = None
        self._glide_obj: Glide | None = None  # laufendes Gleiten zum Ziel
        # Geschwindigkeit des Gleitens (0 = sofort): Property liest live
        # aus den Einstellungen; Tests setzen einen Override (siehe
        # _glide_speed)
        self._glide_speed_override: int | None = None
        self._stock_pressed = False  # Druck auf den Nachziehstapel
        self._last_press: tuple[float, float, float] | None = None  # Zeit, X, Y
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
        new_button = Gtk.Button(label="Neues Spiel")
        # GNOME-Pattern: Button löst die App-Action aus statt eines Signals
        new_button.set_action_name("app.new-game")
        new_button.set_tooltip_text("Neues Spiel beginnen (Strg+N)")
        return new_button

    @staticmethod
    def _build_primary_menu_button() -> Gtk.MenuButton:
        """Primär-Menü (Hamburger) mit den App-Actions — HIG-üblich oben rechts."""
        menu = Gio.Menu()
        menu.append("Neues Spiel", "app.new-game")
        section = Gio.Menu()
        section.append("Einstellungen", "app.preferences")
        section.append("Info", "app.about")
        menu.append_section(None, section)

        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_button.set_menu_model(menu)
        menu_button.set_primary(True)
        return menu_button

    def _build_board(self) -> Gtk.Widget:
        """Spielfeld: BoardView auf der abgerundeten Spielfeld-Fläche."""
        self.board = BoardView()
        self.board.set_palette(design.palette_for_dark(self._dark))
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
        glide = self._glide
        if glide is not None:
            # laufendes Gleiten verwerfen: Schwebekarte fällt mit dem Rest weg
            glide.cancel()
        if self._drag is not None:
            # laufenden Drag verwerfen: Schwebekarte entfernen
            self.board.remove(self._drag.ghost)
            self._drag = None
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
            heading="Soll ein neues Spiel begonnen werden?",
            body="Das laufende Spiel geht dabei verloren.",
        )
        dialog.add_response(CONFIRM_RESPONSE_YES, "Ja")
        dialog.add_response(CONFIRM_RESPONSE_NO, "Nein")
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
            title="Kartenbewegung animieren",
            subtitle="Karten gleiten beim Ablegen an ihre neue Position",
        )
        row_confirm = Adw.SwitchRow(
            title="Rückfrage vor neuem Spiel",
            subtitle="Vor dem Verwerfen eines laufenden Spiels nachfragen",
        )
        self._prefs.bind_switch(KEY_ANIMATE_MOVES, row_animate)
        self._prefs.bind_switch(KEY_CONFIRM_NEW_GAME, row_confirm)
        self._preference_rows = {
            KEY_ANIMATE_MOVES: row_animate,
            KEY_CONFIRM_NEW_GAME: row_confirm,
        }

        group = Adw.PreferencesGroup(title="Spiel")
        group.add(row_animate)
        group.add(row_confirm)
        page = Adw.PreferencesPage(title="Allgemein")
        page.add(group)
        return page

    def _on_preferences_dialog_closed(self, _dialog) -> None:
        """Präferenzen-Dialog schließt → Referenz lösen."""
        self._preferences_dialog = None

    # ------------------------------------------------------------------
    # Drag & Drop und Stock (mit Klondike-Regeln)
    # ------------------------------------------------------------------

    def _on_drag_begin(self, _gesture, start_x: float, start_y: float) -> None:
        """Drag-Start: Doppelklick auswerten, Ziehfähigkeit prüfen, Stock merken."""
        glide = self._glide
        if glide is not None:
            # Noch laufendes Gleiten sofort abschließen: Das Brett muss
            # konsistent zum Modell sein, bevor neue Eingaben ausgewertet
            # werden
            glide.finish()
        is_double = self._is_double_click(start_x, start_y)
        self._last_press = (time.monotonic(), start_x, start_y)
        # Doppelklick: oberste Karte direkt auf die passende Foundation
        # befördern — passt sie nirgendwohin, startet ganz normal ein Drag
        if is_double and self._auto_move_to_foundation(start_x, start_y):
            return
        hit = self.board.entry_at(start_x, start_y)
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
                face_down, len(pile) - face_down, self.board.budget
            )
        self.game.remove_cards(pile, cards)
        self.refresh_ui()
        # Schwebende Kopie(n) der gezogenen Karten, über allem anderen
        px, py = self.board.pixel_position(x, y)
        ghost = self.board.show_drag_ghost(cards, px, py, tail_offset)
        self._drag = DragState(
            ghost=ghost, pile=pile, cards=cards, base_x=x, base_y=y,
            last_px=px, last_py=py, tail_offset=tail_offset,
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
        # Rückmeldung: Wo würden die Karten landen? Das gültige Ziel trägt
        # einen Akzentring, damit vor dem Loslassen klar ist, was passiert.
        self.board.set_highlight(
            self.board.overlap_target(drag, self.game.can_drop)
        )

    def _drag_point(
            self, drag: DragState, offset_x: float, offset_y: float
    ) -> tuple[int, int]:
        """Schwebekarten-Position (skaliert), am Fensterrand geklemmt.

        Die Schwebekarten bleiben vollständig im sichtbaren Bereich:
        Wüchsen sie über den Rand hinaus, vergrößerte sich das Brett
        (Gtk.Fixed) über das sichtbare Spielfeld hinaus — die Karten
        „stoßen“ also am Fensterrand an.
        """
        card_w = round(CARD_WIDTH * self.board.scale)
        card_h = round(CARD_HEIGHT * self.board.scale)
        height = card_h + round(
            (len(drag.cards) - 1) * drag.tail_offset * self.board.scale
        )
        base_px, base_py = self.board.pixel_position(drag.base_x, drag.base_y)
        px = round(base_px + offset_x)
        py = round(base_py + offset_y)
        return (
            min(max(px, 0), self._viewport.get_width() - card_w),
            min(max(py, 0), self._viewport.get_height() - height),
        )

    def _on_drag_end(self, _gesture, offset_x: float, offset_y: float) -> None:
        """Drag-Ende: regelkonform ablegen oder Karten zurücklegen."""
        drag = self._drag
        self.board.set_highlight(None)  # Markierung endet mit dem Zug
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
        target = self.board.overlap_target(drag, self.game.can_drop)
        if target is not None and self.game.drop_cards(target, drag.cards):
            # Aufdeckung der Quellsäule erst jetzt: die Karten wurden
            # erfolgreich woanders abgelegt
            self.game.reveal_tableau_top(drag.pile)
        else:
            self.game.restore_cards(drag.pile, drag.cards)
        self._drag = None
        # Das Brett zeigt den neuen Zustand erst, wenn die Schwebekarten
        # an ihrer neuen Position angekommen sind — sie gleiten dorthin
        position = self.board.card_position(drag.cards[0])
        if position is None:
            self._finish_drop()
            return
        to_px, to_py = self.board.pixel_position(position[0], position[1])
        self._start_glide(
            drag.ghost,
            drag.last_px, drag.last_py,
            to_px, to_py,
            on_done=self._finish_drop,
        )

    def _finish_drop(self) -> None:
        """Nach dem Gleiten: Brett an den Spielzustand anpassen, Gewinn prüfen."""
        self.refresh_ui()
        self._check_win()

    def _on_drag_cancel(self, _gesture, _sequence) -> None:
        """Abgebrochener Drag (z. B. durch System): Karte zurück, Brett neu."""
        self.board.set_highlight(None)
        if self._drag is not None:
            self.game.restore_cards(self._drag.pile, self._drag.cards)
            self.refresh_ui()

    # ------------------------------------------------------------------
    # Gleiten: Schwebekarten wandern sanft an ihre neue Position
    # ------------------------------------------------------------------

    @property
    def _glide_speed(self) -> int:
        """Geschwindigkeit des Gleitens in Pixeln je Sekunde (0 = sofort).

        Tests setzen einen Override (0), um deterministisch synchron zu
        prüfen — Einstellungs-Änderungen überschreiben ihn nicht.
        """
        if self._glide_speed_override is not None:
            return self._glide_speed_override
        return DROP_GLIDE_SPEED_PX_S if self._prefs.animate_moves else 0

    @_glide_speed.setter
    def _glide_speed(self, value: int) -> None:
        self._glide_speed_override = value

    @property
    def _glide(self) -> Glide | None:
        """Laufendes Gleiten oder None — ein beendetes Gleiten zählt als None."""
        if self._glide_obj is not None and self._glide_obj.finished:
            return None
        return self._glide_obj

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

        Mit `self._glide_speed == 0` oder zusammenfallenden Positionen
        endet das Gleiten sofort (ohne Frame-Callback) — Tests nutzen
        das für ein deterministisches, synchrones Verhalten.
        """
        glide = Glide(
            self.board, ghost,
            from_px, from_py, to_px, to_py,
            speed_px_s=self._glide_speed,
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
        hit = self.board.entry_at(x, y)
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
        # Karte an der Quelle aus dem Modell nehmen; das Brett zeigt den
        # neuen Quell-Stand sofort (wie beim Drag), das Ziel erst mit der
        # Ankunft des Gleitens — sonst stünde die Karte doppelt da
        self.game.remove_cards(pile, cards)
        self.refresh_ui()
        self.game.drop_cards(target, cards)
        # Aufdeckung der Quellsäule wie bei jedem erfolgreichen Ablegen
        self.game.reveal_tableau_top(pile)
        # Karte gleitet als Schwebekarte von ihrer alten Position zur
        # Foundation; der Gewinn-Dialog wartet auf die Ankunft
        old_px, old_py = self.board.pixel_position(wx, wy)
        position = self.board.card_position(cards[0])
        if position is None:
            self._finish_drop()
            return True
        ghost = self.board.show_drag_ghost(cards, old_px, old_py, tail_offset=0.0)
        to_px, to_py = self.board.pixel_position(position[0], position[1])
        self._start_glide(
            ghost, old_px, old_py,
            to_px, to_py,
            on_done=self._finish_drop,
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
            dialog.add_response(WIN_RESPONSE_NEW_GAME, "Neues Spiel")
            dialog.add_response(WIN_RESPONSE_CLOSE, "Schließen")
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
    app = SolitudeApp()
    return app.run()


if __name__ == "__main__":
    main()
