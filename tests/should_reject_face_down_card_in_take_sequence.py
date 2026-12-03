"""Eine verdeckte Karte kann nicht aufgenommen werden."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauRejectsFaceDownCard(unittest.TestCase):
    def test_tableau_rejects_face_down_card(self):
        game = fresh_game()
        pile = game.tableau[2]
        pile.extend([card("♠", "5", face_up=False), card("♥", "4")])

        self.assertEqual(game.take_sequence(pile, list(pile)[0]), [])


if __name__ == "__main__":
    unittest.main()
