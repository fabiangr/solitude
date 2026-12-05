"""UI: Die Präferenzen-Schalter sind an GSettings gebunden."""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.settings import KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestPreferenceRowsBinding(UIDragTestCase):
    def test_switch_rows_follow_settings(self):
        settings_obj = self.win._prefs.settings
        self.win.show_preferences()  # synchron: Dialog und Zeilen existieren sofort
        rows = self.win._preference_rows

        self.assertEqual(
            rows[KEY_ANIMATE_MOVES].get_active(),
            settings_obj.get_boolean(KEY_ANIMATE_MOVES),
        )
        self.assertEqual(
            rows[KEY_CONFIRM_NEW_GAME].get_active(),
            settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME),
        )
        self.win._preferences_dialog.close()

    def test_toggling_row_writes_to_settings(self):
        settings_obj = self.win._prefs.settings
        self.win.show_preferences()  # synchron: Dialog und Zeilen existieren sofort
        row = self.win._preference_rows[KEY_ANIMATE_MOVES]
        original = settings_obj.get_boolean(KEY_ANIMATE_MOVES)

        row.set_active(not original)
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_ANIMATE_MOVES) == (not original)
        ))

        row.set_active(original)  # Zustand zurücksetzen
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_ANIMATE_MOVES) == original
        ))
        self.win._preferences_dialog.close()


if __name__ == "__main__":
    unittest.main()
