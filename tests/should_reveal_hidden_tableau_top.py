"""reveal_tableau_top deckt die verdeckte oberste Karte auf."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRevealsHiddenTop(unittest.TestCase):
    def test_reveals_hidden_top(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3", face_up=False)])

        game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)
        self.assertEqual(pile.top().rank, "3")


if __name__ == "__main__":
    unittest.main()
