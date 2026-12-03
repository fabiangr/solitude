"""Nachziehstapel: Ziehen holt die oberste Karte offen in den Ablagestapel."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestDrawMovesTopCardFaceUpToWaste(unittest.TestCase):
    def test_draw_moves_top_card_face_up_to_waste(self):
        game = fresh_game()
        a, b = card("♠", "A"), card("♥", "2")
        game.stock.extend([a, b])  # top = b

        game.draw_from_stock()

        self.assertIs(game.waste.top(), b)
        self.assertTrue(b.face_up)
        self.assertEqual(len(game.stock), 1)
        self.assertIs(game.stock.top(), a)


if __name__ == "__main__":
    unittest.main()
