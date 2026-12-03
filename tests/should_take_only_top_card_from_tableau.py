"""Nur die oberste Karte eines Tableau-Stapels kann aufgenommen werden."""
import unittest

from helpers import card, fresh_game


class TestTableauTopCardOnly(unittest.TestCase):
    def test_tableau_top_card_only(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertEqual(game.take_sequence(pile, pile.top()), [pile.top()])


if __name__ == "__main__":
    unittest.main()
