"""Die Foundation nimmt nur Einzelkarten, keine Folgen."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import card, fresh_game  # noqa: E402


class TestFoundationRejectsMultiCard(unittest.TestCase):
    def test_foundation_rejects_multi_card(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(
            game.can_drop(foundation, [card("♠", "2"), card("♠", "3")])
        )


if __name__ == "__main__":
    unittest.main()
