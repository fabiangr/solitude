"""UI: Klick auf den leeren Nachziehstapel recycelt den Ablagestapel."""
import unittest

from ui_support import UIDragTestCase, card


class TestStockClickRecyclesWaste(UIDragTestCase):
    def test_stock_click_recycles_waste(self):
        game = self.win.game
        game.waste.extend([card("♠", "A"), card("♥", "2"), card("♦", "3")])

        self._stock_click()

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        self.assertFalse(game.stock.top().face_up)


if __name__ == "__main__":
    unittest.main()
