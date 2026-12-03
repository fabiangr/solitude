"""Nur die oberste Karte eines Tableau-Stapels kann aufgenommen werden."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauTopCardOnly(unittest.TestCase):
    def test_tableau_top_card_only(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertEqual(game.take_sequence(pile, pile.top()), [pile.top()])


if __name__ == "__main__":
    unittest.main()
