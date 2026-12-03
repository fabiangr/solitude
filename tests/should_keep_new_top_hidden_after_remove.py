"""Nach dem Entnehmen bleibt die neue oberste Tableau-Karte verdeckt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRemoveTopFromTableauKeepsNewTopHidden(unittest.TestCase):
    def test_remove_top_from_tableau_keeps_new_top_hidden(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3", face_up=False), card("♦", "2")])

        self.assertTrue(game.remove_cards(pile, [pile.top()]))

        self.assertEqual(len(pile), 2)
        self.assertFalse(pile.top().face_up, "Aufdeckung erst bei erfolgreichem Ablegen")
        self.assertEqual(pile.top().rank, "3")
        # die Aufdeckung erfolgt explizit
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)


if __name__ == "__main__":
    unittest.main()
