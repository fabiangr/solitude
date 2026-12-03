"""UI: Doppelklick befördert die oberste Tableau-Karte auf die passende Foundation."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase, card  # noqa: E402


class TestDoubleClickMovesTableauCardToFoundation(UIDragTestCase):
    def test_double_click_moves_tableau_card_to_foundation(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        self._double_click(game.tableau[0])

        self.assertIs(game.foundations[0].top().rank, "3")
        self.assertTrue(game.tableau[0].top().face_up, "Quelle muss aufdecken")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
