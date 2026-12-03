"""UI: Doppelklick erfordert zwei Presses an nahezu derselben Stelle."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestDoubleClickRequiresNearbyPresses(UIDragTestCase):
    def test_double_click_requires_nearby_presses(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px + 30, py)  # zu weit weg
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
