"""Nach dem Entnehmen aus der Foundation bleibt die oberste Karte offen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestRemoveFromFoundationKeepsTopOpen(unittest.TestCase):
    def test_remove_from_foundation_keeps_top_open(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertTrue(game.remove_cards(foundation, [foundation.top()]))

        self.assertTrue(foundation.top().face_up)
        self.assertEqual(foundation.top().rank, "A")


if __name__ == "__main__":
    unittest.main()
