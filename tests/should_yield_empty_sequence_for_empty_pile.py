"""take_sequence auf leerem Stapel liefert eine leere Liste."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import fresh_game  # noqa: E402


class TestEmptyPileYieldsEmpty(unittest.TestCase):
    def test_empty_pile_yields_empty(self):
        game = fresh_game()

        self.assertEqual(game.take_sequence(game.tableau[0], None), [])


if __name__ == "__main__":
    unittest.main()
