"""Nachzieh- und Ablagestapel sind keine Ablegeziele."""
import unittest

from helpers import card, fresh_game


class TestRejectsStockAndWasteAsTarget(unittest.TestCase):
    def test_rejects_stock_and_waste_as_target(self):
        game = fresh_game()

        self.assertFalse(game.can_drop(game.stock, [card("♠", "K")]))
        self.assertFalse(game.can_drop(game.waste, [card("♠", "K")]))


if __name__ == "__main__":
    unittest.main()
