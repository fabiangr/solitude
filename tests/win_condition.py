# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gewinnbedingung: Wann ist das Spiel gewonnen?

Gewonnen ist, wer alle 52 Karten auf die vier Foundations bringt —
der Gewinn-Dialog erscheint nach dem finalen Ablegen und wird bei
einem neuen Spiel zurückgesetzt.
"""
import unittest

from helpers import Game, card, fresh_game
from ui_support import UIDragTestCase


class WinCondition(unittest.TestCase):
    def should_win_with_all_52_cards_on_foundations(self):
        # given: ein Spiel, dessen vier Foundations komplett gefüllt sind
        game = fresh_game()
        for foundation, suit in zip(game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])

        # then: das Spiel ist gewonnen
        self.assertTrue(game.is_won)

    def should_not_be_won_in_a_fresh_game(self):
        # given: ein frisch austeiltes Spiel
        game = fresh_game()

        # then: es ist nicht gewonnen
        self.assertFalse(game.is_won)

    def should_not_win_with_one_card_missing(self):
        # given: fast vollständige Foundations — eine Karte liegt auf dem Tisch
        game = fresh_game()
        for foundation, suit in zip(game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])
        missing = game.foundations[3].take_top()
        game.tableau[0].add(missing)

        # then: eine fehlende Karte verhindert den Gewinn
        self.assertFalse(game.is_won)


class WinDialog(UIDragTestCase):
    def should_show_the_win_dialog_after_the_final_foundation_drop(self):
        # given: ein fast gewonnenes Spiel — ♣K liegt auf Tableau 0
        self._fill_almost_won()
        game = self.win.game

        # when: die letzte Karte per Drag auf die Foundation gebracht wird
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(game.foundations[3]))
        dx, dy = tx - px, ty - py
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)
        self._pump(100)

        # then: das Spiel ist gewonnen und der Dialog ist offen
        self.assertTrue(game.is_won)
        self.assertTrue(self.win._win_dialog_open)
        if self.win._win_dialog is not None:
            self.win._win_dialog.close()

    def should_reset_the_win_dialog_state_on_new_game(self):
        # given: ein Fenster mit offener Gewinn-Dialog-Markierung
        self.win._win_dialog_open = True

        # when: ein neues Spiel startet
        self.win.new_game()

        # then: der Dialog-Zustand ist zurückgesetzt
        self.assertFalse(self.win._win_dialog_open)

    def should_not_win_when_cards_return_to_source(self):
        # given: ein fast gewonnenes Spiel
        self._fill_almost_won()
        game = self.win.game

        # when: die letzte Karte auf der eigenen Quelle abgelegt wird
        self._drag(game.tableau[0], 0, 0)  # ablegen auf der Quelle → zurück

        # then: kein Gewinn, kein Dialog
        self.assertFalse(game.is_won)
        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
