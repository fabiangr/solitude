# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Aufnahme-Regeln: Was darf von welchem Stapel genommen werden?

take_sequence liefert nur regelkonform Entnehmbares: der Stock nie,
Waste und Foundation nur die offene oberste Karte, das Tableau eine
absteigende, farbwechselnde offene Folge ab der gefassten Karte.
remove_cards entfernt nur Karten, die exakt am Stapelende liegen.
"""
import unittest

from helpers import card, fresh_game


class TakeRules(unittest.TestCase):
    def should_never_yield_cards_from_stock(self):
        # given: ein Stock mit verdeckten Karten
        game = fresh_game()
        game.stock.extend([card("♠", "9", face_up=False)])

        # when: versucht wird, die oberste Stock-Karte aufzunehmen
        sequence = game.take_sequence(game.stock, game.stock.top())

        # then: der Stock gibt nichts her
        self.assertEqual(sequence, [])

    def should_yield_only_the_top_card_from_waste(self):
        # given: ein Waste mit zwei Karten
        game = fresh_game()
        waste = [card("♠", "2"), card("♥", "5")]
        game.waste.extend(waste)

        # when: die untere und die oberste Karte aufgenommen werden
        lower = game.take_sequence(game.waste, waste[0])
        top = game.take_sequence(game.waste, game.waste.top())

        # then: nur die oberste Karte ist entnehmbar
        self.assertEqual(lower, [])
        self.assertEqual(top, [game.waste.top()])

    def should_yield_only_the_top_card_from_foundation(self):
        # given: eine Foundation mit zwei Karten
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        # when: die untere und die oberste Karte aufgenommen werden
        lower = game.take_sequence(foundation, list(foundation)[0])
        top = game.take_sequence(foundation, foundation.top())

        # then: nur die oberste Karte ist entnehmbar
        self.assertEqual(lower, [])
        self.assertEqual(top, [foundation.top()])

    def should_yield_only_the_top_card_from_tableau(self):
        # given: eine Säule mit verdeckter und offener Karte
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        # when: die oberste Karte aufgenommen wird
        sequence = game.take_sequence(pile, pile.top())

        # then: nur diese eine Karte kommt heraus
        self.assertEqual(sequence, [pile.top()])

    def should_take_open_sequences_from_any_open_card(self):
        # given: eine Säule mit drei offenen Karten in Folge
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8"),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)

        # when: ab der mittleren offenen Karte gegriffen wird
        sequence = game.take_sequence(pile, cards[1])

        # then: die ganze offene Folge ab dieser Karte kommt heraus
        self.assertEqual(sequence, cards[1:])

    def should_reject_face_down_cards_in_take_sequence(self):
        # given: eine Säule mit verdeckter unterer Karte
        game = fresh_game()
        pile = game.tableau[2]
        pile.extend([card("♠", "5", face_up=False), card("♥", "4")])

        # when: die verdeckte Karte gegriffen wird
        sequence = game.take_sequence(pile, list(pile)[0])

        # then: sie ist nicht entnehmbar
        self.assertEqual(sequence, [])

    def should_reject_broken_sequences(self):
        # given: zwei offene Karten ohne fortlaufende Folge
        game = fresh_game()
        pile = game.tableau[3]
        pile.extend(
            [card("♠", "5", face_up=False), card("♥", "8"), card("♠", "3")]
        )
        cards = list(pile)

        # when: ab der mittleren Karte gegriffen wird
        sequence = game.take_sequence(pile, cards[1])

        # then: die Folge ist unzulässig
        self.assertEqual(sequence, [])

    def should_yield_empty_sequence_for_empty_pile(self):
        # given: ein Spiel mit leerer Säule
        game = fresh_game()

        # when: auf der leeren Säule gegriffen wird
        sequence = game.take_sequence(game.tableau[0], None)

        # then: eine leere Folge kommt zurück
        self.assertEqual(sequence, [])


class RemoveRules(unittest.TestCase):
    def should_remove_open_sequences_from_tableau(self):
        # given: eine Säule mit offener Folge über einer verdeckten Karte
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8", face_up=False),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)[1:]

        # when: die offene Folge entfernt wird
        removed = game.remove_cards(pile, cards)

        # then: nur die verdeckte Karte bleibt; das Aufdecken geschieht explizit
        self.assertTrue(removed)
        self.assertEqual(len(pile), 1)
        self.assertEqual(pile.top().rank, "9")
        self.assertFalse(pile.top().face_up)
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def should_reject_removing_cards_that_are_not_at_the_end(self):
        # given: eine Säule mit zwei Karten und eine fremde Karte
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        # when: die fremde Karte entfernt werden soll
        removed = game.remove_cards(pile, [card("♣", "9")])

        # then: die Entnahme scheitert und der Stapel bleibt unverändert
        self.assertFalse(removed)
        self.assertEqual(len(pile), 2)


if __name__ == "__main__":
    unittest.main()
