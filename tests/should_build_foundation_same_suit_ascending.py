"""Die Foundation baut aufsteigend in gleicher Farbe weiter."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestFoundationFollowsSameSuitRankUp(unittest.TestCase):
    def test_foundation_follows_same_suit_rank_up(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertTrue(game.can_drop(foundation, [card("♠", "2")]))
        self.assertFalse(game.can_drop(foundation, [card("♠", "3")]))
        self.assertFalse(game.can_drop(foundation, [card("♥", "2")]))


if __name__ == "__main__":
    unittest.main()
