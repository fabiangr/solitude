"""Die Foundation nimmt nur Einzelkarten, keine Folgen."""
import unittest

from helpers import card, fresh_game


class TestFoundationRejectsMultiCard(unittest.TestCase):
    def test_foundation_rejects_multi_card(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(
            game.can_drop(foundation, [card("♠", "2"), card("♠", "3")])
        )


if __name__ == "__main__":
    unittest.main()
