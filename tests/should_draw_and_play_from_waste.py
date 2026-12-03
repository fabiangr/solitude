"""Integration: Karte ziehen und aus dem Ablagestapel ausspielen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestDrawAndPlayFromWaste(unittest.TestCase):
    def test_draw_and_play_from_waste(self):
        game = fresh_game()
        game.stock.extend([card("♦", "A"), card("♥", "7")])
        game.draw_from_stock()

        seq = game.take_sequence(game.waste, game.waste.top())
        self.assertEqual(len(seq), 1)

        tableau = game.tableau[0]
        tableau.add(card("♠", "8"))
        self.assertTrue(game.can_drop(tableau, seq))
        self.assertTrue(game.drop_cards(tableau, seq))
        self.assertTrue(tableau.top().face_up)


if __name__ == "__main__":
    unittest.main()
