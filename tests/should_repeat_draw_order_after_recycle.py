"""Nach dem Recycling wird die ursprüngliche Zugreihenfolge wiederholt."""
import unittest

from helpers import card, fresh_game


class TestRecycleRepeatsDrawOrder(unittest.TestCase):
    def test_recycle_repeats_draw_order(self):
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)
        game.draw_from_stock()  # Recycling
        game.draw_from_stock()  # erster Zug des neuen Zyklus

        self.assertIs(game.waste.top(), waste[0])


if __name__ == "__main__":
    unittest.main()
