"""Eine leere Tableau-Säule nimmt nur einen König."""
import unittest

from helpers import card, fresh_game


class TestTableauEmptyNeedsKing(unittest.TestCase):
    def test_tableau_empty_needs_king(self):
        game = fresh_game()
        tableau = game.tableau[0]

        self.assertTrue(game.can_drop(tableau, [card("♠", "K")]))
        self.assertFalse(game.can_drop(tableau, [card("♥", "Q")]))
        # Sequenz mit Königsstart ist auch erlaubt
        self.assertTrue(
            game.can_drop(tableau, [card("♥", "K"), card("♠", "Q")])
        )


if __name__ == "__main__":
    unittest.main()
