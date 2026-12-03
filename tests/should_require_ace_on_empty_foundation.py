"""Eine leere Foundation nimmt nur ein Ass."""
import unittest

from helpers import card, fresh_game


class TestFoundationEmptyNeedsAce(unittest.TestCase):
    def test_foundation_empty_needs_ace(self):
        game = fresh_game()
        foundation = game.foundations[0]

        self.assertTrue(game.can_drop(foundation, [card("♦", "A")]))
        self.assertFalse(game.can_drop(foundation, [card("♦", "2")]))


if __name__ == "__main__":
    unittest.main()
