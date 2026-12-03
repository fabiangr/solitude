"""Das Tableau baut abwechselnd farbig und absteigend weiter."""
import unittest

from helpers import card, fresh_game


class TestTableauAlternatingColorsDescending(unittest.TestCase):
    def test_tableau_alternating_colors_descending(self):
        game = fresh_game()
        tableau = game.tableau[1]
        tableau.add(card("♥", "9"))

        self.assertTrue(game.can_drop(tableau, [card("♠", "8")]))
        self.assertTrue(game.can_drop(tableau, [card("♣", "8")]))
        # gleiche Farbe (rot auf rot bzw. schwarz auf schwarz)
        self.assertFalse(game.can_drop(tableau, [card("♦", "8")]))
        self.assertFalse(game.can_drop(tableau, [card("♥", "8")]))
        # falscher Rang
        self.assertFalse(game.can_drop(tableau, [card("♠", "7")]))
        # Karte auf gleicher Farbe
        tableau.add(card("♠", "8"))
        self.assertFalse(game.can_drop(tableau, [card("♦", "8")]))


if __name__ == "__main__":
    unittest.main()
