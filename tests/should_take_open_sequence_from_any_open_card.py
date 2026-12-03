"""Eine offene Folge kann ab jeder offenen Karte aufgenommen werden."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauOpenSequenceFromAnyOpenCard(unittest.TestCase):
    def test_tableau_open_sequence_from_any_open_card(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8"),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)

        self.assertEqual(game.take_sequence(pile, cards[1]), cards[1:])


if __name__ == "__main__":
    unittest.main()
