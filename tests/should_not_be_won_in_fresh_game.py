"""Ein frisch austeiltes Spiel ist nicht gewonnen."""
import unittest

from helpers import fresh_game


class TestFreshGameNotWon(unittest.TestCase):
    def test_fresh_game_not_won(self):
        game = fresh_game()

        self.assertFalse(game.is_won)


if __name__ == "__main__":
    unittest.main()
