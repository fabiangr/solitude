"""UI: Die Quelle wird erst nach erfolgreichem Ablegen aufgedeckt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestSourceHiddenUntilSuccessfulDrop(UIDragTestCase):
    def test_source_hidden_until_successful_drop(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        tableau[1].add(card("♠", "4"))
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        # Quelle zeigt die darunter liegende Karte, aber noch VERDECKT
        self.assertFalse(
            tableau[0].top().face_up, "Aufdeckung erst beim erfolgreichen Ablegen"
        )
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(tableau[1].top().rank, "3")
        self.assertTrue(tableau[0].top().face_up, "nach erfolgreichem Ablegen aufgedeckt")


if __name__ == "__main__":
    unittest.main()
