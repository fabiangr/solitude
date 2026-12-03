"""Eine leere Tableau-Säule nimmt nur einen König."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestTableauEmptyNeedsKing(unittest.TestCase):
    def test_tableau_empty_needs_king(self):
        game = fresh_game()
        tableau = game.tableau[0]

        self.assertTrue(game.can_drop(tableau, [card("♠", "K")]))
        self.assertFalse(game.can_drop(tableau, [card("♥", "Q")]))
        # Sequenz mit Königsstart ist auch erlaubt
        self.assertTrue(
            game.can_drop(tableau, [card("♥", "K"), card("♠", "Q")])
        )


if __name__ == "__main__":
    unittest.main()
