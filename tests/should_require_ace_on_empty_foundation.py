"""Eine leere Foundation nimmt nur ein Ass."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestFoundationEmptyNeedsAce(unittest.TestCase):
    def test_foundation_empty_needs_ace(self):
        game = fresh_game()
        foundation = game.foundations[0]

        self.assertTrue(game.can_drop(foundation, [card("♦", "A")]))
        self.assertFalse(game.can_drop(foundation, [card("♦", "2")]))


if __name__ == "__main__":
    unittest.main()
