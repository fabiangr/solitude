"""Preferences-Objekt: Ohne Settings-Objekt gelten die Schema-Defaults.

GTK-frei (nur Gio) — darum eigener sys.path-Setup statt ui_support.
"""
import sys
import unittest
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from solitude.settings import (  # noqa: E402
    DEFAULTS,
    KEY_WINDOW_SIZE,
    Preferences,
)


class TestDefaultsWithoutSettings(unittest.TestCase):
    def setUp(self):
        self.prefs = Preferences(None)

    def test_booleans_fall_back_to_defaults(self):
        self.assertTrue(self.prefs.animate_moves)
        self.assertTrue(self.prefs.confirm_new_game)

    def test_window_size_falls_back_to_default(self):
        self.assertEqual(self.prefs.window_size, DEFAULTS[KEY_WINDOW_SIZE])

    def test_save_window_size_without_settings_is_ignored(self):
        self.prefs.save_window_size(1234, 5678)  # darf nicht werfen


if __name__ == "__main__":
    unittest.main()
