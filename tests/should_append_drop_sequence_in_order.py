"""drop_cards hängt eine Folge in der übergebenen Reihenfolge an."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestDropCardsAppendsSequenceInOrder(unittest.TestCase):
    def test_drop_cards_appends_sequence_in_order(self):
        game = fresh_game()
        tableau = game.tableau[0]
        tableau.add(card("♥", "9"))

        seq = [card("♠", "8"), card("♦", "7")]
        self.assertTrue(game.drop_cards(tableau, seq))
        self.assertIs(tableau.top(), seq[-1])
        self.assertEqual([c.rank for c in tableau], ["9", "8", "7"])


if __name__ == "__main__":
    unittest.main()
