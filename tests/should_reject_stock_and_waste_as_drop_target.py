"""Nachzieh- und Ablagestapel sind keine Ablegeziele."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRejectsStockAndWasteAsTarget(unittest.TestCase):
    def test_rejects_stock_and_waste_as_target(self):
        game = fresh_game()

        self.assertFalse(game.can_drop(game.stock, [card("♠", "K")]))
        self.assertFalse(game.can_drop(game.waste, [card("♠", "K")]))


if __name__ == "__main__":
    unittest.main()
