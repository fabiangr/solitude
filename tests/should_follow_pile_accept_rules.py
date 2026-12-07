"""Regeln des Ablegens: can_drop/accept prüfen vor dem Anhängen.

Foundations nehmen Einzelkarten farbgleich aufsteigend (Ass startet),
Tableau-Säulen absteigend farbwechselnd (König startet) — geprüft wird
die erste Karte der Folge, angehängt wird erst nach bestandener Prüfung.
"""
import unittest

from helpers import card, fresh_game


class TestFoundationRules(unittest.TestCase):
    def test_foundation_empty_needs_ace(self):
        game = fresh_game()
        foundation = game.foundations[0]

        self.assertTrue(game.can_drop(foundation, [card("♦", "A")]))
        self.assertFalse(game.can_drop(foundation, [card("♦", "2")]))

    def test_foundation_rejects_multi_card(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(
            game.can_drop(foundation, [card("♠", "2"), card("♠", "3")])
        )


class TestTableauRules(unittest.TestCase):
    def test_tableau_empty_needs_king(self):
        game = fresh_game()
        tableau = game.tableau[0]

        self.assertTrue(game.can_drop(tableau, [card("♠", "K")]))
        self.assertFalse(game.can_drop(tableau, [card("♥", "Q")]))
        # Sequenz mit Königsstart ist auch erlaubt
        self.assertTrue(
            game.can_drop(tableau, [card("♥", "K"), card("♠", "Q")])
        )

    def test_tableau_rejects_wrong_first_of_sequence(self):
        game = fresh_game()
        tableau = game.tableau[2]
        tableau.add(card("♥", "9"))

        # erste Karte der Folge muss passen, nicht nur die oberste
        self.assertFalse(
            game.can_drop(tableau, [card("♠", "6"), card("♦", "5")])
        )
        self.assertTrue(
            game.can_drop(tableau, [card("♠", "8"), card("♦", "7")])
        )


class TestDropCards(unittest.TestCase):
    def test_rejects_empty_card_list(self):
        game = fresh_game()

        self.assertFalse(game.can_drop(game.tableau[0], []))

    def test_drop_cards_appends_sequence_in_order(self):
        game = fresh_game()
        tableau = game.tableau[0]
        tableau.add(card("♥", "9"))

        seq = [card("♠", "8"), card("♦", "7")]
        self.assertTrue(game.drop_cards(tableau, seq))
        self.assertIs(tableau.top(), seq[-1])
        self.assertEqual([c.rank for c in tableau], ["9", "8", "7"])

    def test_drop_cards_validates_and_appends(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(game.drop_cards(foundation, [card("♥", "2")]))
        self.assertEqual(len(foundation), 1)

        self.assertTrue(game.drop_cards(foundation, [card("♠", "2")]))
        self.assertEqual(foundation.top().rank, "2")


if __name__ == "__main__":
    unittest.main()
