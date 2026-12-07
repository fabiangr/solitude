"""Regeln des Aufnehmens: Was gibt welcher Stapel her?

take_sequence liefert nur, was regelkonform entnehmbar ist: der Stock
nie, Waste und Foundation nur die offene oberste Karte, das Tableau eine
absteigende, farbwechselnde offene Folge ab der gefassten Karte.
remove_cards entfernt nur Karten, die exakt am Stapelende liegen.
"""
import unittest

from helpers import card, fresh_game


class TestPickUpRules(unittest.TestCase):
    def test_stock_never_takable(self):
        game = fresh_game()
        game.stock.extend([card("♠", "9", face_up=False)])

        self.assertEqual(
            game.take_sequence(game.stock, game.stock.top()), []
        )

    def test_waste_only_top(self):
        game = fresh_game()
        waste = [card("♠", "2"), card("♥", "5")]
        game.waste.extend(waste)

        self.assertEqual(game.take_sequence(game.waste, waste[0]), [])
        self.assertEqual(
            game.take_sequence(game.waste, game.waste.top()),
            [game.waste.top()],
        )

    def test_foundation_top_only(self):
        game = fresh_game()
        foundation = game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertEqual(game.take_sequence(foundation, list(foundation)[0]), [])
        self.assertEqual(
            game.take_sequence(foundation, foundation.top()), [foundation.top()]
        )

    def test_tableau_top_card_only(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertEqual(game.take_sequence(pile, pile.top()), [pile.top()])

    def test_tableau_open_sequence_from_any_open_card(self):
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

        self.assertEqual(game.take_sequence(pile, cards[1]), cards[1:])

    def test_tableau_rejects_face_down_card(self):
        game = fresh_game()
        pile = game.tableau[2]
        pile.extend([card("♠", "5", face_up=False), card("♥", "4")])

        self.assertEqual(game.take_sequence(pile, list(pile)[0]), [])

    def test_tableau_rejects_broken_sequence(self):
        game = fresh_game()
        pile = game.tableau[3]
        # künstlich: zwei offene Karten ohne fortlaufende Folge
        pile.extend(
            [card("♠", "5", face_up=False), card("♥", "8"), card("♠", "3")]
        )
        cards = list(pile)

        self.assertEqual(game.take_sequence(pile, cards[1]), [])

    def test_empty_pile_yields_empty(self):
        game = fresh_game()

        self.assertEqual(game.take_sequence(game.tableau[0], None), [])


class TestRemoveCards(unittest.TestCase):
    def test_remove_sequence_from_tableau(self):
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

        self.assertTrue(game.remove_cards(pile, cards))

        self.assertEqual(len(pile), 1)
        self.assertEqual(pile.top().rank, "9")
        self.assertFalse(pile.top().face_up)
        game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def test_remove_rejects_mismatch(self):
        game = fresh_game()
        pile = game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertFalse(game.remove_cards(pile, [card("♣", "9")]))
        self.assertEqual(len(pile), 2)


if __name__ == "__main__":
    unittest.main()
