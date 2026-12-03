"""UI: Ablegen auf der Quelle zählt nicht als Gewinn."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase  # noqa: E402


class TestDropOnSourceDoesNotWin(UIDragTestCase):
    def test_drop_on_source_does_not_win(self):
        self._fill_almost_won()
        game = self.win.game

        self._drag(game.tableau[0], 0, 0)  # ablegen auf der Quelle → zurück

        self.assertFalse(game.is_won)
        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
