"""Ein frisch austeiltes Spiel ist nicht gewonnen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import fresh_game  # noqa: E402


class TestFreshGameNotWon(unittest.TestCase):
    def test_fresh_game_not_won(self):
        game = fresh_game()

        self.assertFalse(game.is_won)


if __name__ == "__main__":
    unittest.main()
