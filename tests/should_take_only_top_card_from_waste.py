"""Aus dem Ablagestapel ist nur die oberste Karte aufnehmbar."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestWasteOnlyTop(unittest.TestCase):
    def test_waste_only_top(self):
        game = fresh_game()
        waste = [card("♠", "2"), card("♥", "5")]
        game.waste.extend(waste)

        self.assertEqual(game.take_sequence(game.waste, waste[0]), [])
        self.assertEqual(
            game.take_sequence(game.waste, game.waste.top()),
            [game.waste.top()],
        )


if __name__ == "__main__":
    unittest.main()
