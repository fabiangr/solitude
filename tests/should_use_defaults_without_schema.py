"""settings-Fassade: Ohne Settings-Objekt gelten die Schema-Defaults.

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
    KEY_ANIMATE_MOVES,
    KEY_CONFIRM_NEW_GAME,
    KEY_WINDOW_SIZE,
    get_boolean,
    get_window_size,
    set_window_size,
)


class TestDefaultsWithoutSettings(unittest.TestCase):
    def test_booleans_fall_back_to_defaults(self):
        self.assertTrue(get_boolean(None, KEY_ANIMATE_MOVES))
        self.assertTrue(get_boolean(None, KEY_CONFIRM_NEW_GAME))

    def test_window_size_falls_back_to_default(self):
        self.assertEqual(get_window_size(None), DEFAULTS[KEY_WINDOW_SIZE])

    def test_set_window_size_without_settings_is_ignored(self):
        set_window_size(None, 1234, 5678)  # darf nicht werfen


if __name__ == "__main__":
    unittest.main()
