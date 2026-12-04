"""UI: Der Präferenzen-Dialog öffnet mit den beiden Schaltern."""
import unittest

from ui_support import UIDragTestCase, await_condition  # noqa: E402  (initialisiert gi/GTK)
from gi.repository import Adw  # noqa: E402
from solitude.settings import KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME  # noqa: E402


class TestPreferencesDialog(UIDragTestCase):
    def test_show_preferences_opens_dialog_with_rows(self):
        # show_preferences() ist synchron: Dialog und Zeilen existieren sofort
        self.win.show_preferences()

        dialog = self.win._preferences_dialog
        self.assertIsInstance(dialog, Adw.PreferencesDialog)
        self.assertEqual(
            set(self.win._preference_rows),
            {KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME},
        )

        dialog.close()
        # "closed" feuert erst mit Abschluss der Schließen-Animation
        self.assertTrue(await_condition(
            lambda: self.win._preferences_dialog is None, timeout_ms=2000
        ))


if __name__ == "__main__":
    unittest.main()
