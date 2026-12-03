"""Die Foundation baut aufsteigend in gleicher Farbe weiter."""
import unittest

from helpers import card, fresh_game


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
