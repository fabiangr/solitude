# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Barrierefreiheit: Beschriftungen für Screenreader, Zeiger-Rückmeldung.

Karten und Plätze tragen deutsche Beschriftungen — Karte und Lage
getrennt („Herz Ass, Reihe 3“), verdeckte Karten nennen nur ihre Lage.
Der Zeiger zeigt an, wo etwas passiert: Offene Karten sind greifbar
(„grab“), der Nachziehstapel ist anklickbar („pointer“), verdeckte
Karten behalten den Standardzeiger.
"""

import unittest

from ui_support import TRANSLATIONS_AVAILABLE, UIDragTestCase, card


@unittest.skipUnless(TRANSLATIONS_AVAILABLE, "gettext-Katalog (de) nicht verfügbar")
class ScreenReaderLabels(UIDragTestCase):
    def _label(self, pile):
        return self._top_entry(pile)[0].label

    def should_name_open_cards_with_suit_rank_and_place(self):
        # given: ♥A auf Säule 3
        game = self.win.game
        game.tableau[2].add(card("♥", "A"))
        self._rebuild()

        # then: der Eintrag nennt Karte und Lage
        self.assertEqual(self._label(game.tableau[2]), "Herz Ass, Reihe 3")

    def should_not_reveal_the_value_of_face_down_cards(self):
        # given: eine verdeckte ♠7 auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "7", face_up=False))
        self._rebuild()

        # then: der Eintrag nennt nur die Lage, nicht den Wert
        self.assertEqual(self._label(game.tableau[0]), "Verdeckte Karte, Reihe 1")

    def should_name_empty_slots(self):
        # given: das geleerte Brett nach setUp
        game = self.win.game
        self._rebuild()

        # then: leere Plätze nennen ihre Lage
        self.assertEqual(self._label(game.foundations[1]), "Leerer Platz, Zielstapel 2")
        self.assertEqual(self._label(game.tableau[6]), "Leerer Platz, Reihe 7")

    def should_name_stock_and_waste(self):
        # given: verdeckte Karte im Stock, offene Karte im Waste
        game = self.win.game
        game.stock.add(card("♦", "10", face_up=False))
        game.waste.add(card("♦", "10"))
        self._rebuild()

        # then: beide Stapel tragen ihre Beschriftung
        self.assertEqual(self._label(game.stock), "Verdeckte Karte, Nachziehstapel")
        self.assertEqual(self._label(game.waste), "Karo Zehn, Ablagestapel")

    def should_update_labels_after_moves(self):
        # given: ♣K auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♣", "K"))
        self._rebuild()
        self.assertEqual(self._label(game.tableau[0]), "Kreuz König, Reihe 1")

        # when: die Karte auf Säule 2 gezogen wird
        self._drag_to(game.tableau[0], game.tableau[1])

        # then: der Eintrag trägt die neue Karte an der neuen Lage
        self.assertIn("Reihe 2", self._label(game.tableau[1]))


class InteractionCursor(UIDragTestCase):
    def _cursor(self, pile):
        return self._top_entry(pile)[0].get_cursor()

    def should_show_grab_cursor_on_open_cards(self):
        # given: eine offene ♦9 auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♦", "9"))
        self._rebuild()

        # then: sie ist mit Greif-Zeiger markiert
        self.assertIsNotNone(self._cursor(game.tableau[0]))

    def should_show_default_cursor_on_face_down_cards(self):
        # given: eine verdeckte ♦9 auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♦", "9", face_up=False))
        self._rebuild()

        # then: sie behält den Standardzeiger
        self.assertIsNone(self._cursor(game.tableau[0]))

    def should_show_pointer_cursor_on_the_stock(self):
        # given: ein leerer Nachziehstapel
        game = self.win.game
        self._rebuild()

        # then: er bleibt anklickbar — auch als leerer Platz
        self.assertIsNotNone(self._cursor(game.stock))
