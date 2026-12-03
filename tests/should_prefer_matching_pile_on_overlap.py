"""UI: Bei mehreren überlappten Stapeln gewinnt der regelkonforme."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import COLUMN_PITCH, TABLEAU_TOP, UIDragTestCase, card  # noqa: E402


class TestOverlapPrefersMatchingPile(UIDragTestCase):
    def test_overlap_prefers_matching_pile(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win._scale
        dy = (80 - TABLEAU_TOP) * self.win._scale
        hit = self.win._entry_at(px + dx, py + dy)
        assert hit is not None
        self.assertIs(
            hit[3], game.tableau[3],
            "Vorbedingung: Cursor liegt auf dem unpassenden Slot",
        )

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[3].is_empty())


if __name__ == "__main__":
    unittest.main()
