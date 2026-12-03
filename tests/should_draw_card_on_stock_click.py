"""UI: Klick auf den Nachziehstapel zieht eine Karte offen in den Ablagestapel."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestStockClickDrawsCard(UIDragTestCase):
    def test_stock_click_draws_card(self):
        game = self.win.game
        game.stock.extend([card("♠", "A", face_up=False), card("♥", "2", face_up=False)])

        self._stock_click()

        self.assertIs(game.waste.top().rank, "2")
        self.assertTrue(game.waste.top().face_up)
        self.assertEqual(len(game.stock), 1)


if __name__ == "__main__":
    unittest.main()
