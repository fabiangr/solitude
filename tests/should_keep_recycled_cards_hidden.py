"""Beim Ziehen aus recycelten Karten wird nur die gezogene Karte aufgedeckt."""
import unittest

from helpers import card, fresh_game


class TestDrawKeepsRecycledCardsHidden(unittest.TestCase):
    def test_draw_keeps_recycled_cards_hidden(self):
        game = fresh_game()
        game.waste.extend([card("♠", "A"), card("♥", "2")])
        game.draw_from_stock()  # Recycling
        game.draw_from_stock()  # zieht ♠A wieder offen

        self.assertIs(game.waste.top().suit, "♠")
        self.assertTrue(game.waste.top().face_up)
        # die verbleibende recycelte Karte bleibt verdeckt
        self.assertFalse(list(game.stock)[0].face_up)


if __name__ == "__main__":
    unittest.main()
