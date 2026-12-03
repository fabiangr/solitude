"""UI: Doppelklick auf einer Foundation lässt die Karte dort (kein Ass-Springen)."""
import unittest

from ui_support import UIDragTestCase, card


class TestDoubleClickOnFoundationCardDoesNothing(UIDragTestCase):
    def test_double_click_on_foundation_card_does_nothing(self):
        game = self.win.game
        game.foundations[0].add(card("♠", "A"))
        self._rebuild()

        self._double_click(game.foundations[0])
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertEqual(len(game.foundations[0]), 1)
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
