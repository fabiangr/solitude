"""UI: Der Präferenzen-Dialog öffnet mit den beiden Schaltern."""
import unittest

from ui_support import UIDragTestCase  # noqa: E402  (initialisiert gi/GTK)
from gi.repository import Adw  # noqa: E402
from solitude.settings import KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME  # noqa: E402


class TestPreferencesDialog(UIDragTestCase):
    def test_show_preferences_opens_dialog_with_rows(self):
        self.win.show_preferences()
        self._pump(100)

        window = self.win._preferences_window
        self.assertIsInstance(window, Adw.PreferencesWindow)
        self.assertEqual(
            set(self.win._preference_rows),
            {KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME},
        )

        window.close()
        self._pump(100)
        self.assertIsNone(self.win._preferences_window)


if __name__ == "__main__":
    unittest.main()
