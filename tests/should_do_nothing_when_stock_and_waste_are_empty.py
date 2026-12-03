"""Ziehen bei leerem Nachzieh- und Ablagestapel ändert nichts."""
import unittest

from helpers import fresh_game


class TestDrawWithBothEmptyDoesNothing(unittest.TestCase):
    def test_draw_with_both_empty_does_nothing(self):
        game = fresh_game()

        game.draw_from_stock()

        self.assertTrue(game.stock.is_empty())
        self.assertTrue(game.waste.is_empty())


if __name__ == "__main__":
    unittest.main()
