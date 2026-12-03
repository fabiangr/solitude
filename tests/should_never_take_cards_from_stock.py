"""Aus dem Nachziehstapel kann nie eine Karte aufgenommen werden."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestStockNeverTakable(unittest.TestCase):
    def test_stock_never_takable(self):
        game = fresh_game()
        game.stock.extend([card("♠", "9", face_up=False)])

        self.assertEqual(
            game.take_sequence(game.stock, game.stock.top()), []
        )


if __name__ == "__main__":
    unittest.main()
