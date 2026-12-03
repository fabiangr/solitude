"""UI: Neues Spiel setzt den Gewinn-Dialog-Zustand zurück."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase  # noqa: E402


class TestNewGameResetsWinDialog(UIDragTestCase):
    def test_new_game_resets_win_dialog(self):
        self.win._win_dialog_open = True

        self.win.new_game()

        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
