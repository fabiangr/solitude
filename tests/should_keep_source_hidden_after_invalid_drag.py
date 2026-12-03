"""UI: Nach ungültigem Drag bleibt die Quelle verdeckt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestSourceStaysHiddenAfterInvalidMove(UIDragTestCase):
    def test_source_stays_hidden_after_invalid_move(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        self.assertIs(tableau[0].top().rank, "3")
        # die darunter liegende Karte bleibt verdeckt
        self.assertFalse(list(tableau[0])[0].face_up, "Rückkehr ohne Aufdeckung")


if __name__ == "__main__":
    unittest.main()
