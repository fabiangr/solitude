"""Alle 52 Karten auf den Foundations bedeuten Gewinn."""
import unittest

from helpers import Game, card, fresh_game


class TestFullFoundationsWin(unittest.TestCase):
    def test_full_foundations_win(self):
        game = fresh_game()
        for foundation, suit in zip(game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])

        self.assertTrue(game.is_won)


if __name__ == "__main__":
    unittest.main()
