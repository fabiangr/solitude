"""Ziehen bei leerem Nachzieh- und Ablagestapel ändert nichts."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import fresh_game  # noqa: E402


class TestDrawWithBothEmptyDoesNothing(unittest.TestCase):
    def test_draw_with_both_empty_does_nothing(self):
        game = fresh_game()

        game.draw_from_stock()

        self.assertTrue(game.stock.is_empty())
        self.assertTrue(game.waste.is_empty())


if __name__ == "__main__":
    unittest.main()
