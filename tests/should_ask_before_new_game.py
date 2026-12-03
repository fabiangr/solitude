"""UI: Der Neu-Button fragt nach, bevor ein neues Spiel beginnt."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import UIDragTestCase  # noqa: E402


def _cards_in_play(win) -> int:
    """Karten auf allen Stapeln (Tisch ist nach setUp leer)."""
    game = win.game
    piles = [game.stock, game.waste, *game.foundations, *game.tableau]
    return sum(len(pile) for pile in piles)


class TestNewGameAsksForConfirmation(UIDragTestCase):
    def test_new_game_shows_question_and_waits(self):
        self.win.confirm_new_game()
        self._pump(100)

        dialog = self.win._confirm_dialog
        self.assertIsNotNone(dialog)
        self.assertEqual(
            dialog.get_heading(), "Soll ein neues Spiel begonnen werden?"
        )
        # Noch nichts passiert: der geleerte Tisch bleibt leer
        self.assertEqual(_cards_in_play(self.win), 0)
        dialog.close()

    def test_answer_nein_keeps_running_game(self):
        self.win.confirm_new_game()
        self._pump(100)
        dialog = self.win._confirm_dialog

        dialog.emit("response", "nein")
        self._pump(100)

        self.assertIsNone(self.win._confirm_dialog)
        self.assertEqual(_cards_in_play(self.win), 0)

    def test_answer_ja_starts_new_game(self):
        self.win.confirm_new_game()
        self._pump(100)
        dialog = self.win._confirm_dialog

        dialog.emit("response", "ja")
        self._pump(100)

        self.assertIsNone(self.win._confirm_dialog)
        self.assertEqual(_cards_in_play(self.win), 52)


if __name__ == "__main__":
    unittest.main()