"""UI: Doppelklick erfordert einen zeitnahen zweiten Press."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestDoubleClickRequiresQuickSecondPress(UIDragTestCase):
    def test_double_click_requires_quick_second_press(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        # vorigen Press künstlich altern: der zweite zählt nicht mehr
        assert self.win._last_press is not None
        last_time, last_x, last_y = self.win._last_press
        self.win._last_press = (last_time - 10.0, last_x, last_y)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
