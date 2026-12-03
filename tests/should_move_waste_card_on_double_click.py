"""UI: Doppelklick befördert die oberste Ablagestapel-Karte auf die passende Foundation."""
import unittest

from ui_support import UIDragTestCase, card


class TestDoubleClickMovesWasteCardToFoundation(UIDragTestCase):
    def test_double_click_moves_waste_card_to_foundation(self):
        game = self.win.game
        game.foundations[2].add(card("♦", "8"))
        game.waste.add(card("♦", "9"))
        self._rebuild()

        self._double_click(game.waste)

        self.assertIs(game.foundations[2].top().rank, "9")
        self.assertTrue(game.waste.is_empty())
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
