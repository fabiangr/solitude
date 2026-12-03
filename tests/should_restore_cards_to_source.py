"""restore_cards legt abgebrochene Karten an der Quelle zurück."""
import unittest

from helpers import card, fresh_game


class TestRestoreCardsReturnsToSource(unittest.TestCase):
    def test_restore_cards_returns_to_source(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend([card("♠", "9", face_up=False)])
        seq = [card("♥", "8"), card("♠", "7")]

        game.restore_cards(pile, seq)

        self.assertEqual(len(pile), 3)
        self.assertIs(pile.top(), seq[-1])


if __name__ == "__main__":
    unittest.main()
