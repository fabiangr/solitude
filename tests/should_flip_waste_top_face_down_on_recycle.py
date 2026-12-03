"""Recycling bei leerem Nachziehstapel kehrt den Ablagestapel um und verdeckt die Karten."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestDrawFlipsWasteTopFaceDownOnRecycle(unittest.TestCase):
    def test_draw_flips_waste_top_face_down_on_recycle(self):
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)  # top = ♦3 (zuletzt gezogen)

        game.draw_from_stock()  # Recycling

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        # Recycling kehrt die Reihenfolge um: die zuerst gezogene Karte
        # wird beim nächsten Zug wieder zuerst gezogen
        self.assertIs(game.stock.top(), waste[0])
        self.assertFalse(game.stock.top().face_up)


if __name__ == "__main__":
    unittest.main()
