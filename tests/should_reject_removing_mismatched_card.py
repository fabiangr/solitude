"""Eine fremde Karte wird nicht entnommen und der Stapel unverändert gelassen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRemoveRejectsMismatch(unittest.TestCase):
    def test_remove_rejects_mismatch(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertFalse(game.remove_cards(pile, [card("♣", "9")]))
        self.assertEqual(len(pile), 2)


if __name__ == "__main__":
    unittest.main()
