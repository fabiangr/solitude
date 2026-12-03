"""UI: Neues Spiel setzt den Gewinn-Dialog-Zustand zurück."""
import unittest

from ui_support import UIDragTestCase


class TestNewGameResetsWinDialog(UIDragTestCase):
    def test_new_game_resets_win_dialog(self):
        self.win._win_dialog_open = True

        self.win.new_game()

        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
