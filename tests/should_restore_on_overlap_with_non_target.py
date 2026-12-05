"""UI: Überlappt die Karte nur Stock/Waste, wird zurückgelegt."""
import unittest

from ui_support import COLUMN_PITCH, TABLEAU_TOP, UIDragTestCase, card


class TestOverlapWithNonTargetPileRestores(UIDragTestCase):
    def test_overlap_with_non_target_pile_restores(self):
        game = self.win.game
        game.waste.add(card("♦", "5"))
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # ♠8 in den Waste schieben (dorthin wird nie abgelegt)
        dx = COLUMN_PITCH * self.win.board.scale
        dy = (40 - TABLEAU_TOP) * self.win.board.scale

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIsNone(self.win._drag)
        self.assertIs(game.tableau[0].top().rank, "8")
        self.assertIs(game.waste.top().rank, "5")


if __name__ == "__main__":
    unittest.main()
