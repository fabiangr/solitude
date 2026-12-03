"""Aus der Foundation ist nur die oberste Karte aufnehmbar."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestFoundationTopOnly(unittest.TestCase):
    def test_foundation_top_only(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertEqual(game.take_sequence(foundation, list(foundation)[0]), [])
        self.assertEqual(
            game.take_sequence(foundation, foundation.top()), [foundation.top()]
        )


if __name__ == "__main__":
    unittest.main()
