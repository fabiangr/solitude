# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gemeinsame Basis der Drag-&-Drop-UI-Tests.

Benötigt eine GTK-Anzeige (Display) — andernfalls werden die Tests
übersprungen. Die eigentlichen Testfälle liegen in should_*.py.
"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
_DATA = str(Path(__file__).resolve().parents[1] / "data")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

# UI-Tests prüfen deutsche Beschriftungen: Sprache deterministisch auf
# Deutsch setzen (unabhängig von der Systemsprache). Fehlt der Katalog,
# überspringen sich die Text-Assertions (TRANSLATIONS_AVAILABLE).
os.environ["LANGUAGE"] = "de"


def _prepare_gsettings_env() -> None:
    """Isoliert GSettings für die UI-Tests (eigenes Schema, Memory-Backend).

    Kompiliert das Schema in ein temporäres Verzeichnis und leitet die
    GIO-Umgebungsvariablen dorthin; als Backend dient das in-memory-
    Backend (synchron, ohne Datei und ohne das Flush-/Monitor-Race des
    Keyfile-Backends), das Konfigurationsverzeichnis zeigt zusätzlich
    in ein Temp-Verzeichnis. Tests lesen und schreiben damit ihre
    eigenen Einstellungen — weder installiertes Schema noch die echte
    Nutzer-Konfiguration (dconf) werden berührt. Ohne
    glib-compile-schemas bleibt alles beim Standard: Tests, die
    Einstellungen brauchen, überspringen sich dann (SETTINGS_AVAILABLE).
    """
    if not os.environ.get("GSETTINGS_SCHEMA_DIR"):
        compiler = shutil.which("glib-compile-schemas")
        if compiler is None:
            return
        schema_dir = tempfile.mkdtemp(prefix="solitude-schemas-")
        try:
            subprocess.run(
                [compiler, "--targetdir", schema_dir, _DATA],
                check=True,
                capture_output=True,
            )
        except subprocess.SubprocessError:
            return
        config_dir = tempfile.mkdtemp(prefix="solitude-gsettings-")
        atexit.register(shutil.rmtree, schema_dir, ignore_errors=True)
        atexit.register(shutil.rmtree, config_dir, ignore_errors=True)
        os.environ["GSETTINGS_SCHEMA_DIR"] = schema_dir
        os.environ["GSETTINGS_BACKEND"] = "memory"
        os.environ["XDG_CONFIG_HOME"] = config_dir


_prepare_gsettings_env()

import gi  # noqa: E402

gi.require_version("Gdk", "4.0")  # vor dem Gdk-Import (sonst PyGIWarning)
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Gdk, Gio, Gtk, GLib  # noqa: E402

from solitude import i18n as _i18n  # noqa: E402

# Übersetzungen binden (Katalog aus po/ im Checkout, sonst Installation).
# Ohne Katalog (kein msgfmt, keine Installation) bleiben die englischen
# Quelltexte — die Text-Assertions überspringen sich dann.
_i18n.install()
TRANSLATIONS_AVAILABLE = _i18n.available("de")

from helpers import card, clear_table  # noqa: E402
from solitude.board_layout import (  # noqa: E402
    CARD_HEIGHT,
    CARD_WIDTH,
    COLUMN_PITCH,
    TABLEAU_TOP,
)
from solitude.game import Game  # noqa: E402
from solitude.main import MainWindow  # noqa: E402
from solitude.settings import load_settings  # noqa: E402

# Einstellungen testbar? (False ohne glib-compile-schemas bzw. Schema)
SETTINGS_AVAILABLE = load_settings() is not None


def await_gsettings(check, timeout_ms: int = 2000) -> bool:
    """Pollt auf GSettings-Folgen; erzwingt vor jedem Prüflauf das Ausschreiben.

    Das GSettings-Backend wendet Änderungen unter Last nicht synchron an —
    Assertionen auf frisch geschriebene Werte warten daher kurz auf die
    Anwendung (`Gio.Settings.sync()` schreibt Pending-Writes weg).
    """
    deadline = GLib.get_monotonic_time() + timeout_ms * 1000
    while GLib.get_monotonic_time() < deadline:
        Gio.Settings.sync()
        if check():
            return True
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)
    return False


def await_condition(check, timeout_ms: int = 4000) -> bool:
    """Pollt, bis `check()` zutrifft (Main-Context iterieren, bis Timeout).

    Für asynchron wirkende GTK-Phänomene im Test — z. B. das über die
    Frame-Clock laufende Gleiten oder Resize-Roundtrips. Der großzügige
    Timeout trägt die Parallel-Last: Unter hoher Systemlast kommen
    Frame-Ticks später, ohne dass ein Testfehler vorliegt.
    """
    deadline = GLib.get_monotonic_time() + timeout_ms * 1000
    while GLib.get_monotonic_time() < deadline:
        if check():
            return True
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)
    return False

# Re-Exports: Testfälle beziehen Konstanten und Helfer aus diesem Modul.
__all__ = [
    "GTK_DISPLAY",
    "SETTINGS_AVAILABLE",
    "TRANSLATIONS_AVAILABLE",
    "UIDragTestCase",
    "await_condition",
    "await_gsettings",
    "CARD_WIDTH",
    "CARD_HEIGHT",
    "COLUMN_PITCH",
    "TABLEAU_TOP",
    "card",
]

try:
    # Gtk.init_check() allein reicht nicht: GTK4 initialisiert den Core
    # auch ohne Anzeige und öffnet den Display erst lazy. Deshalb zusätzlich
    # prüfen, dass wirklich eine Anzeige-Verbindung besteht.
    GTK_DISPLAY = bool(Gtk.init_check()) and Gdk.Display.get_default() is not None
except Exception:  # pragma: no cover - fehlende GTK-Bindings
    GTK_DISPLAY = False


_app = None


def _shared_app() -> Gtk.Application:
    """Eine Application pro Prozess (Testmodule teilen die Registrierung)."""
    global _app
    if _app is None:
        _app = Gtk.Application()
        _app.register(None)
    return _app


@unittest.skipUnless(GTK_DISPLAY, "GTK-Anzeige nicht verfügbar")
class UIDragTestCase(unittest.TestCase):
    """Gemeinsame Basis: Fenster mit deterministischem, geleertem Brett."""

    @classmethod
    def setUpClass(cls):
        if not GTK_DISPLAY:
            raise unittest.SkipTest("GTK-Anzeige nicht verfügbar")
        cls.app = _shared_app()

    def setUp(self):
        self.win = MainWindow(self.app)
        self.win.present()
        self._pump(200)
        clear_table(self.win.game)
        self.win.refresh_ui()
        self._pump(100)
        # UI-Tests prüfen synchron: kein Gleiten nach dem Loslassen
        self.win.drag.speed = 0

    def tearDown(self):
        if self.win is not None:
            self.win.destroy()
        self._pump(100)

    # -- Hilfs ------------------------------------------------------------

    def _pump(self, ms: int = 200) -> None:
        deadline = GLib.get_monotonic_time() + ms * 1000
        while GLib.get_monotonic_time() < deadline:
            GLib.MainContext.default().iteration(False)
            time.sleep(0.01)

    def _top_entry(self, pile):
        return [e for e in self.win.board.entries if e[3] is pile][-1]

    def _center(self, entry):
        _w, x, y, _p = entry
        return self.win.board.pixel_position(
            x + CARD_WIDTH / 2, y + CARD_HEIGHT / 2
        )

    def _viewport(self):
        """Sichtbarer Spielbereich (das Brett füllt den Viewport)."""
        return self.win.game_area.get_child()

    def _assert_board_in_viewport(self):
        """Alle Karten-Einträge liegen vollständig im sichtbaren Bereich."""
        vp = self._viewport()
        for widget, x, y, _pile in self.win.board.entries:
            px, py = self.win.board.pixel_position(x, y)
            self.assertLessEqual(
                px + round(CARD_WIDTH * self.win.board.scale), vp.get_width()
            )
            self.assertLessEqual(
                py + round(CARD_HEIGHT * self.win.board.scale), vp.get_height()
            )

    def _drag_to(self, source, target):
        """Zieht die oberste Karte von `source` auf `target`."""
        px, py = self._center(self._top_entry(source))
        tx, ty = self._center(self._top_entry(target))
        self.win.drag.press(px, py)
        self.win.drag.move(tx - px, ty - py)
        self.win.drag.release(tx - px, ty - py)

    def _drag_to_foundation(self, source):
        """Zieht die oberste Karte Richtung ersten Foundation-Slot.

        Führt nur begin + update aus und gibt den Drag-Offset (dx, dy)
        zurück — der Aufrufer beendet den Drag mit `_on_drag_end` selbst.
        """
        px, py = self._center(self._top_entry(source))
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        return dx, dy

    def _drag(self, pile, dx: float, dy: float) -> None:
        """Simuliert Greifen der obersten Karte und Loslassen mit Offset."""
        entry = self._top_entry(pile)
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

    def _stock_click(self, dx: float = 0.0, dy: float = 0.0) -> None:
        entry = self._top_entry(self.win.game.stock)
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

    def _double_click(self, pile) -> None:
        """Simuliert Doppelklick auf die oberste Karte eines Stapels."""
        entry = self._top_entry(pile)
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)  # erste Taste wieder los
        self.win.drag.press(px, py)  # zweiter Press → Doppelklick

    def _rebuild(self) -> None:
        """Brett nach manuellen Modell-Änderungen neu aufbauen."""
        self.win.refresh_ui()
        self._pump(80)

    def _fill_almost_won(self) -> None:
        """Fast gewonnen: ♠/♥/♦ komplett, ♣ bis Dame — ♣K liegt auf Tableau 0."""
        game = self.win.game
        game.foundations[0].extend(card("♠", r) for r in Game.RANKS)
        game.foundations[1].extend(card("♥", r) for r in Game.RANKS)
        game.foundations[2].extend(card("♦", r) for r in Game.RANKS)
        game.foundations[3].extend(card("♣", r) for r in Game.RANKS[:-1])
        game.tableau[0].add(card("♣", "K"))
        self._rebuild()

