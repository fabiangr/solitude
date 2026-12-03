"""Eine offene Folge lässt sich als Ganzes aus der Säule entnehmen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRemoveSequenceFromTableau(unittest.TestCase):
    def test_remove_sequence_from_tableau(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8", face_up=False),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)[1:]

        self.assertTrue(game.remove_cards(pile, cards))

        self.assertEqual(len(pile), 1)
        self.assertEqual(pile.top().rank, "9")
        self.assertFalse(pile.top().face_up)
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)


if __name__ == "__main__":
    unittest.main()
