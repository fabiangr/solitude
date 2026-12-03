"""UI: Klick mit Mausbewegung auf den Nachziehstapel ist ein Drag, kein Ziehen."""
import unittest

from ui_support import UIDragTestCase, card


class TestStockClickWithMovementDoesNotDraw(UIDragTestCase):
    def test_stock_click_with_movement_does_not_draw(self):
        game = self.win.game
        game.stock.extend([card("♠", "A", face_up=False), card("♥", "2", face_up=False)])

        self._stock_click(dx=30, dy=10)

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 2)


if __name__ == "__main__":
    unittest.main()
