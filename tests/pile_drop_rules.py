# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Ablege-Regeln: Wann nimmt ein Stapel eine Folge auf?

Foundations bauen farbgleich aufsteigend (Ass startet, Einzelkarten),
Tableau-Säulen absteigend farbwechselnd (König startet). Stock und
Waste nehmen nie etwas auf; geprüft wird die erste Karte der Folge,
angehängt wird erst nach bestandener Prüfung.
"""
import unittest

from helpers import card, fresh_game


class FoundationRules(unittest.TestCase):
    def should_accept_only_ace_on_empty_foundation(self):
        # given: eine leere Foundation
        game = fresh_game()
        foundation = game.foundations[0]

        # when: ein Ass und danach eine Zwei geprüft werden
        ace_fits = game.can_drop(foundation, [card("♦", "A")])
        two_fits = game.can_drop(foundation, [card("♦", "2")])

        # then: nur das Ass startet den Aufbau
        self.assertTrue(ace_fits)
        self.assertFalse(two_fits)

    def should_build_foundations_same_suit_ascending(self):
        # given: eine Foundation mit ♠A
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        # when: ♠2, ♠3 und ♥2 geprüft werden
        two_fits = game.can_drop(foundation, [card("♠", "2")])
        three_fits = game.can_drop(foundation, [card("♠", "3")])
        heart_fits = game.can_drop(foundation, [card("♥", "2")])

        # then: weiter geht es nur farbgleich und um einen Rang aufsteigend
        self.assertTrue(two_fits)
        self.assertFalse(three_fits)
        self.assertFalse(heart_fits)

    def should_reject_multi_card_drops_on_foundation(self):
        # given: eine Foundation mit ♠A
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        # when: eine Folge aus zwei Karten abgelegt werden soll
        accepted = game.can_drop(foundation, [card("♠", "2"), card("♠", "3")])

        # then: Foundations nehmen nur Einzelkarten
        self.assertFalse(accepted)


class TableauRules(unittest.TestCase):
    def should_accept_only_king_on_empty_tableau(self):
        # given: eine leere Tableau-Säule
        game = fresh_game()
        tableau = game.tableau[0]

        # when: König, Dame und eine Königs-Folge geprüft werden
        king_fits = game.can_drop(tableau, [card("♠", "K")])
        queen_fits = game.can_drop(tableau, [card("♥", "Q")])
        sequence_fits = game.can_drop(
            tableau, [card("♥", "K"), card("♠", "Q")]
        )

        # then: nur (Folgen mit) Königen starten die Säule
        self.assertTrue(king_fits)
        self.assertFalse(queen_fits)
        self.assertTrue(sequence_fits)

    def should_build_tableau_alternating_colors_descending(self):
        # given: eine Säule mit ♥9
        game = fresh_game()
        tableau = game.tableau[1]
        tableau.add(card("♥", "9"))

        # when: schwarze Achten, rote Achten und ♠7 geprüft werden
        spade_eight = game.can_drop(tableau, [card("♠", "8")])
        club_eight = game.can_drop(tableau, [card("♣", "8")])
        diamond_eight = game.can_drop(tableau, [card("♦", "8")])
        heart_eight = game.can_drop(tableau, [card("♥", "8")])
        wrong_rank = game.can_drop(tableau, [card("♠", "7")])

        # then: absteigend und farbwechselnd — gleiche Farbe oder falscher
        # Rang passen nicht; nach dem Ablegen von ♠8 gilt das Gleiche
        self.assertTrue(spade_eight)
        self.assertTrue(club_eight)
        self.assertFalse(diamond_eight)
        self.assertFalse(heart_eight)
        self.assertFalse(wrong_rank)
        tableau.add(card("♠", "8"))
        self.assertFalse(game.can_drop(tableau, [card("♦", "8")]))

    def should_reject_drops_whose_first_card_does_not_fit(self):
        # given: eine Säule mit ♥9
        game = fresh_game()
        tableau = game.tableau[2]
        tableau.add(card("♥", "9"))

        # when: eine Folge mit unpassender erster und eine mit passender
        # erster Karte geprüft werden
        broken = game.can_drop(tableau, [card("♠", "6"), card("♦", "5")])
        fitting = game.can_drop(tableau, [card("♠", "8"), card("♦", "7")])

        # then: die erste Karte der Folge entscheidet
        self.assertFalse(broken)
        self.assertTrue(fitting)

    def should_reject_stock_and_waste_as_drop_targets(self):
        # given: ein frisches Spiel
        game = fresh_game()

        # when: ein König auf Stock bzw. Waste abgelegt werden soll
        stock_takes = game.can_drop(game.stock, [card("♠", "K")])
        waste_takes = game.can_drop(game.waste, [card("♠", "K")])

        # then: beide sind keine Ablegeziele
        self.assertFalse(stock_takes)
        self.assertFalse(waste_takes)


class DropCards(unittest.TestCase):
    def should_reject_empty_card_lists(self):
        # given: ein frisches Spiel
        game = fresh_game()

        # when: eine leere Kartenliste abgelegt werden soll
        accepted = game.can_drop(game.tableau[0], [])

        # then: sie wird abgelehnt
        self.assertFalse(accepted)

    def should_append_dropped_sequences_in_order(self):
        # given: eine Säule mit ♥9 und eine Folge ♠8, ♦7
        game = fresh_game()
        tableau = game.tableau[0]
        tableau.add(card("♥", "9"))
        sequence = [card("♠", "8"), card("♦", "7")]

        # when: die Folge abgelegt wird
        accepted = game.drop_cards(tableau, sequence)

        # then: die Karten hängen in übergebener Reihenfolge am Stapel
        self.assertTrue(accepted)
        self.assertIs(tableau.top(), sequence[-1])
        self.assertEqual([c.rank for c in tableau], ["9", "8", "7"])

    def should_validate_drops_before_appending(self):
        # given: eine Foundation mit ♠A
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.add(card("♠", "A"))

        # when: ein unzulässiger Drop versucht wird
        rejected = game.drop_cards(foundation, [card("♥", "2")])

        # then: er ändert nichts
        self.assertFalse(rejected)
        self.assertEqual(len(foundation), 1)

        # when: der zulässige Drop versucht wird
        accepted = game.drop_cards(foundation, [card("♠", "2")])

        # then: er hängt an
        self.assertTrue(accepted)
        self.assertEqual(foundation.top().rank, "2")


class GameFlow(unittest.TestCase):
    def should_move_cards_between_piles_via_the_game_api(self):
        # given: eine Säule mit verdeckter ♣5 und offenem ♦A
        game = fresh_game()
        foundation = game.foundations[0]
        pile = game.tableau[0]
        pile.extend([card("♣", "5", face_up=False), card("♦", "A")])

        # when: das Ass auf die Foundation gebracht wird
        sequence = game.take_sequence(pile, pile.top())
        self.assertEqual(len(sequence), 1)
        self.assertTrue(game.remove_cards(pile, sequence))
        self.assertTrue(game.drop_cards(foundation, sequence))
        game.reveal_tableau_top(pile)

        # then: die Quelle deckt auf, das Spiel ist noch nicht gewonnen;
        # das Ass darf auch wieder zurück auf den Tisch
        self.assertTrue(pile.top().face_up, "♣5 muss aufgedeckt sein")
        self.assertEqual(pile.top().rank, "5")
        self.assertFalse(game.is_won)
        back = game.take_sequence(foundation, foundation.top())
        self.assertTrue(game.remove_cards(foundation, back))
        game.tableau[2].add(card("♠", "2"))
        self.assertTrue(game.can_drop(game.tableau[2], back))


if __name__ == "__main__":
    unittest.main()

