"""Eine fehlende Karte verhindert den Gewinn."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import Game, card, fresh_game  # noqa: E402


class TestOneCardMissingNotWon(unittest.TestCase):
    def test_one_card_missing_not_won(self):
        game = fresh_game()
        for foundation, suit in zip(game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])
        missing = game.foundations[3].take_top()
        game.tableau[0].add(missing)

        self.assertFalse(game.is_won)


if __name__ == "__main__":
    unittest.main()
