"""UI: Ablegen auf der Quelle zählt nicht als Gewinn."""
import unittest

from ui_support import UIDragTestCase


class TestDropOnSourceDoesNotWin(UIDragTestCase):
    def test_drop_on_source_does_not_win(self):
        self._fill_almost_won()
        game = self.win.game

        self._drag(game.tableau[0], 0, 0)  # ablegen auf der Quelle → zurück

        self.assertFalse(game.is_won)
        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
