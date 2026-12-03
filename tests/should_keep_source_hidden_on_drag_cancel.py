"""UI: Beim Abbruch des Drags bleibt die Quelle verdeckt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestCancelKeepsSourceHidden(UIDragTestCase):
    def test_cancel_keeps_source_hidden(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.win._on_drag_cancel(None, None)
        self._pump(80)

        self.assertIs(tableau[0].top().rank, "3")
        # die darunter liegende Karte bleibt verdeckt
        self.assertFalse(list(tableau[0])[0].face_up, "Abbruch ohne Aufdeckung")


if __name__ == "__main__":
    unittest.main()
