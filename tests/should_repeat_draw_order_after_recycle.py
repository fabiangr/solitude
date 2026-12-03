"""Nach dem Recycling wird die ursprüngliche Zugreihenfolge wiederholt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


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
