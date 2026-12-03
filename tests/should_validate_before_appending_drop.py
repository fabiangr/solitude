"""drop_cards prüft die Regeln, bevor Karten angehängt werden."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestDropCardsValidatesAndAppends(unittest.TestCase):
    def test_drop_cards_validates_and_appends(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(game.drop_cards(foundation, [card("♥", "2")]))
        self.assertEqual(len(foundation), 1)

        self.assertTrue(game.drop_cards(foundation, [card("♠", "2")]))
        self.assertEqual(foundation.top().rank, "2")


if __name__ == "__main__":
    unittest.main()
