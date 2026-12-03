"""Eine unterbrochene Folge wird nicht aufgenommen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauRejectsBrokenSequence(unittest.TestCase):
    def test_tableau_rejects_broken_sequence(self):
        game = fresh_game()
        pile = game.tableau[3]
        # künstlich: zwei offene Karten ohne fortlaufende Folge
        pile.extend([card("♠", "5", face_up=False), card("♥", "8"), card("♠", "3")])
        cards = list(pile)

        self.assertEqual(game.take_sequence(pile, cards[1]), [])


if __name__ == "__main__":
    unittest.main()
