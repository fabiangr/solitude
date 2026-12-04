"""UI: Beim Schließen wird die aktuelle Fenstergröße gesichert."""
import time
import unittest

from gi.repository import GLib  # noqa: E402
from ui_support import SETTINGS_AVAILABLE, UIDragTestCase  # noqa: E402
from solitude.settings import get_window_size, load_settings  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestSaveWindowSizeOnClose(UIDragTestCase):
    def _stored_size_eventually(self, settings_obj, expected, timeout_ms=2000):
        """Pollt, bis das Backend die Größe liefert (Schreiben ist verzögert)."""
        deadline = GLib.get_monotonic_time() + timeout_ms * 1000
        while GLib.get_monotonic_time() < deadline:
            if get_window_size(settings_obj) == expected:
                return True
            GLib.MainContext.default().iteration(False)
            time.sleep(0.01)
        return False

    def test_closing_window_saves_current_size(self):
        settings_obj = self.win._settings
        self.win.set_default_size(1024, 768)
        self._pump(150)
        expected = (self.win.get_width(), self.win.get_height())

        self.win.close()
        self._pump(150)
        self.win = None  # bereits geschlossen — tearDown muss nichts mehr tun

        self.assertTrue(
            self._stored_size_eventually(settings_obj, expected),
            msg=(
                f"Gespeicherte Größe {get_window_size(settings_obj)} "
                f"statt {expected}; frisches Settings-Objekt liest "
                f"{get_window_size(load_settings())}"
            ),
        )


if __name__ == "__main__":
    unittest.main()
