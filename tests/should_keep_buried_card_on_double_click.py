"""UI: Vergrabene Karten werden per Doppelklick nicht befördert."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import CARD_WIDTH, UIDragTestCase, card  # noqa: E402


class TestDoubleClickOnBuriedCardDoesNothing(UIDragTestCase):
    def test_double_click_on_buried_card_does_nothing(self):
        game = self.win.game
        game.tableau[0].extend([card("♥", "3"), card("♠", "2")])
        self._rebuild()

        # freiliegende Oberkante von ♥3 treffen (♠2 verdeckt den Rest)
        entry = [e for e in self.win._entries if e[3] is game.tableau[0]][0]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        py = (entry[2] + 6) * self.win._scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "2")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
