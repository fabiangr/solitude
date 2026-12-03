"""UI: Der letzte Foundation-Ableger zeigt den Gewinn-Dialog."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase  # noqa: E402


class TestWinViaFoundationDropShowsDialog(UIDragTestCase):
    def test_win_via_foundation_drop_shows_dialog(self):
        self._fill_almost_won()
        game = self.win.game

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(game.foundations[3]))
        dx, dy = tx - px, ty - py
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)
        self._pump(100)

        self.assertTrue(game.is_won)
        self.assertTrue(self.win._win_dialog_open)
        if self.win._win_dialog is not None:
            self.win._win_dialog.close()


if __name__ == "__main__":
    unittest.main()
