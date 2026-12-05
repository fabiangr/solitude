"""UI: Bei deaktivierter Rückfrage startet „Neu“ direkt ein neues Spiel."""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.settings import KEY_CONFIRM_NEW_GAME  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestNewGameWithoutConfirmation(UIDragTestCase):
    def test_disabled_confirmation_starts_directly(self):
        settings_obj = self.win._prefs.settings
        settings_obj.set_boolean(KEY_CONFIRM_NEW_GAME, False)
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME) is False
        ))

        self.win.confirm_new_game()
        self._pump(100)

        self.assertIsNone(self.win._confirm_dialog)
        # Frische klassische Austeilung: Säule 6 hat 7 Karten, Stock 24
        self.assertEqual(len(self.win.game.tableau[6]), 7)
        self.assertEqual(len(self.win.game.stock), 24)

        settings_obj.set_boolean(KEY_CONFIRM_NEW_GAME, True)  # zurücksetzen
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME) is True
        ))


if __name__ == "__main__":
    unittest.main()
