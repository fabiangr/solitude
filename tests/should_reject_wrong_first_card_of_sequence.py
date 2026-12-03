"""Die erste Karte der abgelegten Folge muss auf das Ziel passen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauRejectsWrongFirstOfSequence(unittest.TestCase):
    def test_tableau_rejects_wrong_first_of_sequence(self):
        game = fresh_game()
        tableau = game.tableau[2]
        tableau.add(card("♥", "9"))

        # erste Karte der Folge muss passen, nicht nur die oberste
        self.assertFalse(
            game.can_drop(tableau, [card("♠", "6"), card("♦", "5")])
        )
        self.assertTrue(game.can_drop(tableau, [card("♠", "8"), card("♦", "7")]))


if __name__ == "__main__":
    unittest.main()
