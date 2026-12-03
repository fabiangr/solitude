"""UI: Ein unzulässiger Drag lässt die Karte an der Quelle zurück."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestInvalidMoveReturnsCard(UIDragTestCase):
    def test_invalid_move_returns_card(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))  # illegales Ziel: leere Säule
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        self.assertIs(tableau[0].top().rank, "8")


if __name__ == "__main__":
    unittest.main()
