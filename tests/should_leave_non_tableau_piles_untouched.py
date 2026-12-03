"""reveal_tableau_top touchiert nur Tableau-Stapel."""
import unittest

from helpers import card, fresh_game


class TestLeavesNonTableauPilesUntouched(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
