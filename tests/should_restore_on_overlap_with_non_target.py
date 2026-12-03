"""UI: Überlappt die Karte nur Stock/Waste, wird zurückgelegt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import COLUMN_PITCH, TABLEAU_TOP, UIDragTestCase, card  # noqa: E402


class TestOverlapWithNonTargetPileRestores(UIDragTestCase):
    def test_overlap_with_non_target_pile_restores(self):
        game = self.win.game
        game.waste.add(card("♦", "5"))
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # ♠8 in den Waste schieben (dorthin wird nie abgelegt)
        dx = COLUMN_PITCH * self.win._scale
        dy = (40 - TABLEAU_TOP) * self.win._scale

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIsNone(self.win._drag)
        self.assertIs(game.tableau[0].top().rank, "8")
        self.assertIs(game.waste.top().rank, "5")


if __name__ == "__main__":
    unittest.main()
