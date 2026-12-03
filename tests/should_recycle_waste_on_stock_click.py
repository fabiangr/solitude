"""UI: Klick auf den leeren Nachziehstapel recycelt den Ablagestapel."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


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
