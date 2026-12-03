"""Eine leere Kartenliste wird als Ablegeversuch abgelehnt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from helpers import fresh_game  # noqa: E402


class TestRejectsEmptyCardList(unittest.TestCase):
    def test_rejects_empty_card_list(self):
        game = fresh_game()

        self.assertFalse(game.can_drop(game.tableau[0], []))


if __name__ == "__main__":
    unittest.main()
