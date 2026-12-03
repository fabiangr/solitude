"""UI: Ohne passende Foundation bleibt die Karte liegen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestDoubleClickWithoutFittingFoundationDoesNothing(UIDragTestCase):
    def test_double_click_without_fitting_foundation_does_nothing(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "5"))
        self._rebuild()

        self._double_click(game.tableau[0])
        # zweiter Press mündet nach fehlgeschlagener Auto-Ablage im Drag
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "5")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
