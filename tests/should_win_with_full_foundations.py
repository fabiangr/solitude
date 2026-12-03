"""Alle 52 Karten auf den Foundations bedeuten Gewinn."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import Game, card, fresh_game  # noqa: E402


class TestFullFoundationsWin(unittest.TestCase):
    def test_full_foundations_win(self):
        game = fresh_game()
        for foundation, suit in zip(game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])

        self.assertTrue(game.is_won)


if __name__ == "__main__":
    unittest.main()
