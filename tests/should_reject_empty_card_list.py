"""Eine leere Kartenliste wird als Ablegeversuch abgelehnt."""
import unittest

from helpers import fresh_game


class TestRejectsEmptyCardList(unittest.TestCase):
    def test_rejects_empty_card_list(self):
        game = fresh_game()

        self.assertFalse(game.can_drop(game.tableau[0], []))


if __name__ == "__main__":
    unittest.main()
