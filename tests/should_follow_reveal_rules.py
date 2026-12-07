"""Aufdecken: nur Tableau-Säulen, nur verdeckte oberste Karten.

reveal_tableau_top deckt die verdeckte oberste Karte einer Spielsäule
auf; bereits offene Tops, leere Säulen und Nicht-Tableau-Stapel bleiben
unberührt. Nach dem Entnehmen bleibt die neue oberste Karte zunächst
verdeckt — die Aufdeckung passiert erst nach erfolgreichem Ablegen.
"""
import unittest

from helpers import card, fresh_game


class TestRevealRules(unittest.TestCase):
    def test_reveals_hidden_top(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend(
            [card("♠", "7", face_up=False), card("♥", "3", face_up=False)]
        )

        game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)
        self.assertEqual(pile.top().rank, "3")

    def test_keeps_already_open_top(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.add(card("♥", "9"))

        game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)

    def test_empty_pile_is_ignored(self):
        game = fresh_game()
        pile = game.tableau[2]

        game.reveal_tableau_top(pile)  # darf nicht werfen

        self.assertTrue(pile.is_empty())

    def test_leaves_non_tableau_piles_untouched(self):
        game = fresh_game()
        game.stock.extend([card("♠", "9", face_up=False)])
        game.waste.add(card("♥", "2"))
        game.foundations[0].add(card("♦", "A"))

        for pile in (game.stock, game.waste, game.foundations[0]):
            game.reveal_tableau_top(pile)

        self.assertFalse(game.stock.top().face_up, "Stock bleibt verdeckt")
        self.assertTrue(game.waste.top().face_up)
        self.assertTrue(game.foundations[0].top().face_up)


class TestRemoveKeepsTopState(unittest.TestCase):
    def test_remove_top_from_tableau_keeps_new_top_hidden(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend(
            [
                card("♠", "7", face_up=False),
                card("♥", "3", face_up=False),
                card("♦", "2"),
            ]
        )

        self.assertTrue(game.remove_cards(pile, [pile.top()]))

        self.assertEqual(len(pile), 2)
        self.assertFalse(
            pile.top().face_up, "Aufdeckung erst bei erfolgreichem Ablegen"
        )
        self.assertEqual(pile.top().rank, "3")
        # die Aufdeckung erfolgt explizit
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def test_remove_from_foundation_keeps_top_open(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertTrue(game.remove_cards(foundation, [foundation.top()]))

        self.assertTrue(foundation.top().face_up)
        self.assertEqual(foundation.top().rank, "A")


if __name__ == "__main__":
    unittest.main()
