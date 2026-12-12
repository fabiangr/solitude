# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Aufdeck-Regeln: Wann wird eine oberste Karte sichtbar?

reveal_tableau_top deckt die verdeckte oberste Karte einer Spielsäule
auf; bereits offene Tops, leere Säulen und Nicht-Tableau-Stapel bleiben
unberührt. Nach dem Entnehmen bleibt die neue oberste Karte zunächst
verdeckt — die Aufdeckung passiert erst nach erfolgreichem Ablegen.
"""
import unittest

from helpers import card, fresh_game


class RevealRules(unittest.TestCase):
    def should_reveal_the_hidden_tableau_top(self):
        # given: eine Säule mit verdeckter oberster Karte
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend(
            [card("♠", "7", face_up=False), card("♥", "3", face_up=False)]
        )

        # when: das Aufdecken ausgelöst wird
        game.reveal_tableau_top(pile)

        # then: die oberste Karte ist sichtbar
        self.assertTrue(pile.top().face_up)
        self.assertEqual(pile.top().rank, "3")

    def should_keep_already_open_tops_open(self):
        # given: eine Säule mit offener oberster Karte
        game = fresh_game()
        pile = game.tableau[1]
        pile.add(card("♥", "9"))

        # when: das Aufdecken ausgelöst wird
        game.reveal_tableau_top(pile)

        # then: die Karte bleibt offen
        self.assertTrue(pile.top().face_up)

    def should_ignore_empty_tableau_piles(self):
        # given: eine leere Tableau-Säule
        game = fresh_game()
        pile = game.tableau[2]

        # when: das Aufdecken ausgelöst wird
        game.reveal_tableau_top(pile)  # darf nicht werfen

        # then: die Säule bleibt leer
        self.assertTrue(pile.is_empty())

    def should_leave_non_tableau_piles_untouched(self):
        # given: verdeckter Stock, offener Waste und offene Foundation
        game = fresh_game()
        game.stock.extend([card("♠", "9", face_up=False)])
        game.waste.add(card("♥", "2"))
        game.foundations[0].add(card("♦", "A"))

        # when: das Aufdecken auf allen drei Stapeln ausgelöst wird
        for pile in (game.stock, game.waste, game.foundations[0]):
            game.reveal_tableau_top(pile)

        # then: kein Stapel ändert seinen Sichtbarkeitszustand
        self.assertFalse(game.stock.top().face_up, "Stock bleibt verdeckt")
        self.assertTrue(game.waste.top().face_up)
        self.assertTrue(game.foundations[0].top().face_up)


class RemoveKeepsTopState(unittest.TestCase):
    def should_keep_new_tableau_top_hidden_after_remove(self):
        # given: eine Säule mit zwei verdeckten und einer offenen Karte
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend(
            [
                card("♠", "7", face_up=False),
                card("♥", "3", face_up=False),
                card("♦", "2"),
            ]
        )

        # when: die offene Karte entfernt wird
        removed = game.remove_cards(pile, [pile.top()])

        # then: die neue oberste Karte bleibt verdeckt — bis explizit
        # aufgedeckt wird
        self.assertTrue(removed)
        self.assertEqual(len(pile), 2)
        self.assertFalse(
            pile.top().face_up, "Aufdeckung erst bei erfolgreichem Ablegen"
        )
        self.assertEqual(pile.top().rank, "3")
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def should_keep_foundation_top_open_after_remove(self):
        # given: eine Foundation mit ♠A unter ♠2
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        # when: die oberste Karte entfernt wird
        removed = game.remove_cards(foundation, [foundation.top()])

        # then: das darunterliegende Ass bleibt offen
        self.assertTrue(removed)
        self.assertTrue(foundation.top().face_up)
        self.assertEqual(foundation.top().rank, "A")


if __name__ == "__main__":
    unittest.main()
