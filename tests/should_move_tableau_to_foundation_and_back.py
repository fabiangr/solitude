"""Integration: Tableau → Foundation und zurück über die Modell-API."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauToFoundationAndBack(unittest.TestCase):
    def test_tableau_to_foundation_and_back(self):
        game = fresh_game()
        foundation = game.foundations[0]
        pile = game.tableau[0]
        pile.extend([card("♣", "5", face_up=False), card("♦", "A")])

        seq = game.take_sequence(pile, pile.top())
        self.assertEqual(len(seq), 1)
        self.assertTrue(game.remove_cards(pile, seq))
        self.assertFalse(pile.top().face_up, "Aufdeckung erst beim erfolgreichen Ablegen")
        self.assertEqual(pile.top().rank, "5")

        self.assertTrue(game.drop_cards(foundation, seq))
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up, "♣5 muss nach erfolgreichem Ablegen aufgedeckt sein")
        self.assertEqual(pile.top().rank, "5")
        self.assertFalse(game.is_won)

        # Rückbau: Ass darf von der Foundation zurück auf den Tisch
        back = game.take_sequence(foundation, foundation.top())
        self.assertTrue(game.remove_cards(foundation, back))
        game.tableau[2].add(card("♠", "2"))
        self.assertTrue(game.can_drop(game.tableau[2], back))


if __name__ == "__main__":
    unittest.main()
