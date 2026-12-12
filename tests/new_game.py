# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Neues Spiel: Rückfrage je Einstellung.

Der Neu-Button fragt nach, bevor ein laufendes Spiel verworfen wird —
„Ja" startet die neue Partie, „Nein" lässt alles liegen. Bei
deaktivierter Einstellung startet ein neues Spiel direkt.
"""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.settings import KEY_CONFIRM_NEW_GAME  # noqa: E402


def _cards_in_play(win) -> int:
    """Karten auf allen Stapeln (Tisch ist nach setUp leer)."""
    game = win.game
    piles = [game.stock, game.waste, *game.foundations, *game.tableau]
    return sum(len(pile) for pile in piles)


class ConfirmationDialog(UIDragTestCase):
    def should_ask_before_starting_a_new_game(self):
        # given: ein geleertes Spielfeld
        # when: das neue Spiel angefordert wird
        self.win.confirm_new_game()
        self._pump(100)

        # then: die Rückfrage ist offen und es ist noch nichts passiert
        dialog = self.win._confirm_dialog
        self.assertIsNotNone(dialog)
        self.assertEqual(
            dialog.get_heading(), "Soll ein neues Spiel begonnen werden?"
        )
        self.assertEqual(_cards_in_play(self.win), 0)
        dialog.close()

    def should_keep_the_running_game_when_declined(self):
        # given: eine offene Rückfrage
        self.win.confirm_new_game()
        self._pump(100)
        dialog = self.win._confirm_dialog

        # when: mit „Nein" geantwortet wird
        dialog.emit("response", "nein")
        self._pump(100)

        # then: der Dialog schließt und das (leere) Spiel bleibt unverändert
        self.assertIsNone(self.win._confirm_dialog)
        self.assertEqual(_cards_in_play(self.win), 0)

    def should_start_a_new_game_when_confirmed(self):
        # given: eine offene Rückfrage
        self.win.confirm_new_game()
        self._pump(100)
        dialog = self.win._confirm_dialog

        # when: mit „Ja" geantwortet wird
        dialog.emit("response", "ja")
        self._pump(100)

        # then: der Dialog schließt und eine frische Partie (52 Karten) liegt
        self.assertIsNone(self.win._confirm_dialog)
        self.assertEqual(_cards_in_play(self.win), 52)


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class DisabledConfirmation(UIDragTestCase):
    def should_start_directly_when_confirmation_is_disabled(self):
        # given: die Rückfrage ist in den Einstellungen deaktiviert
        settings_obj = self.win._prefs.settings
        settings_obj.set_boolean(KEY_CONFIRM_NEW_GAME, False)
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME) is False
        ))

        # when: das neue Spiel angefordert wird
        self.win.confirm_new_game()
        self._pump(100)

        # then: keine Rückfrage — es startet direkt eine frische Partie
        self.assertIsNone(self.win._confirm_dialog)
        self.assertEqual(len(self.win.game.tableau[6]), 7)
        self.assertEqual(len(self.win.game.stock), 24)

        # nachträglich: Einstellung wiederherstellen
        settings_obj.set_boolean(KEY_CONFIRM_NEW_GAME, True)
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME) is True
        ))


if __name__ == "__main__":
    unittest.main()
