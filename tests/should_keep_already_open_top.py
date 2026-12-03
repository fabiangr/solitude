"""reveal_tableau_top lässt bereits offene Karten offen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestKeepsAlreadyOpenTop(unittest.TestCase):
    def test_keeps_already_open_top(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.add(card("♥", "9"))

        game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)


if __name__ == "__main__":
    unittest.main()
