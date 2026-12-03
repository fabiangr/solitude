"""reveal_tableau_top auf leerer Säule wirft nicht."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import fresh_game  # noqa: E402


class TestEmptyPileIsIgnored(unittest.TestCase):
    def test_empty_pile_is_ignored(self):
        game = fresh_game()
        pile = game.tableau[2]

        game.reveal_tableau_top(pile)  # darf nicht werfen

        self.assertTrue(pile.is_empty())


if __name__ == "__main__":
    unittest.main()
