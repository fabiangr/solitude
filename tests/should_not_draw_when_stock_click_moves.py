"""UI: Klick mit Mausbewegung auf den Nachziehstapel ist ein Drag, kein Ziehen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestStockClickWithMovementDoesNotDraw(UIDragTestCase):
    def test_stock_click_with_movement_does_not_draw(self):
        game = self.win.game
        game.stock.extend([card("♠", "A", face_up=False), card("♥", "2", face_up=False)])

        self._stock_click(dx=30, dy=10)

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 2)


if __name__ == "__main__":
    unittest.main()
