# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Nachzieh- und Ablagestapel: Ziehen, Klicken, Recycling.

Ein Klick (ohne Bewegung) auf den Nachziehstapel zieht die oberste Karte
offen in den Ablagestapel; ist der Stock leer, dreht sich der Waste
verdeckt zurück (Recycling), sodass der neue Zyklus dieselbe
Zugreihenfolge wiederholt. Bewegen während des Presses ist ein Drag,
kein Ziehen.
"""
import unittest

from helpers import card, fresh_game
from ui_support import UIDragTestCase


class DrawFromStock(unittest.TestCase):
    def should_draw_the_top_card_face_up_to_the_waste(self):
        # given: ein Stock mit zwei verdeckten Karten
        game = fresh_game()
        a, b = card("♠", "A"), card("♥", "2")
        game.stock.extend([a, b])  # top = b

        # when: gezogen wird
        game.draw_from_stock()

        # then: die oberste Karte liegt offen im Waste, der Stock schrumpft
        self.assertIs(game.waste.top(), b)
        self.assertTrue(b.face_up)
        self.assertEqual(len(game.stock), 1)
        self.assertIs(game.stock.top(), a)

    def should_recycle_the_waste_face_down_when_the_stock_is_empty(self):
        # given: ein leerer Stock und ein Waste mit drei Karten
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)  # top = ♦3 (zuletzt gezogen)

        # when: bei leerem Stock gezogen wird
        game.draw_from_stock()  # Recycling

        # then: der Waste kehrt verdeckt in den Stock zurück, Reihenfolge
        # umgedreht — die zuerst gezogene Karte liegt oben
        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        self.assertIs(game.stock.top(), waste[0])
        self.assertFalse(game.stock.top().face_up)

    def should_repeat_the_draw_order_after_recycling(self):
        # given: ein Waste mit drei Karten, der recycelt wurde
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)
        game.draw_from_stock()  # Recycling

        # when: der erste Zug des neuen Zyklus erfolgt
        game.draw_from_stock()

        # then: es kommt wieder die zuerst gezogene Karte
        self.assertIs(game.waste.top(), waste[0])

    def should_keep_recycled_cards_hidden_while_drawing(self):
        # given: ein Waste mit zwei Karten, der recycelt und erneut gezogen hat
        game = fresh_game()
        game.waste.extend([card("♠", "A"), card("♥", "2")])
        game.draw_from_stock()  # Recycling
        game.draw_from_stock()  # zieht ♠A wieder offen

        # then: nur die gezogene Karte ist offen, der Rest bleibt verdeckt
        self.assertIs(game.waste.top().suit, "♠")
        self.assertTrue(game.waste.top().face_up)
        self.assertFalse(list(game.stock)[0].face_up)

    def should_do_nothing_when_stock_and_waste_are_empty(self):
        # given: ein Spiel mit leerem Stock und leerem Waste
        game = fresh_game()

        # when: gezogen wird
        game.draw_from_stock()

        # then: beide Stapel bleiben leer
        self.assertTrue(game.stock.is_empty())
        self.assertTrue(game.waste.is_empty())

    def should_draw_and_play_a_card_from_the_waste(self):
        # given: eine gezogene ♥7 neben einer Säule mit ♠8
        game = fresh_game()
        game.stock.extend([card("♦", "A"), card("♥", "7")])
        game.draw_from_stock()
        tableau = game.tableau[0]
        tableau.add(card("♠", "8"))

        # when: die gezogene Karte auf die Säule gebracht wird
        sequence = game.take_sequence(game.waste, game.waste.top())
        self.assertEqual(len(sequence), 1)
        accepted = game.drop_cards(tableau, sequence)

        # then: die Karte wird regelkonform abgelegt
        self.assertTrue(accepted)
        self.assertTrue(tableau.top().face_up)


class StockClick(UIDragTestCase):
    def should_draw_a_card_on_stock_click(self):
        # given: ein Stock mit zwei verdeckten Karten
        game = self.win.game
        game.stock.extend(
            [card("♠", "A", face_up=False), card("♥", "2", face_up=False)]
        )

        # when: der Stock geklickt wird (Press + Loslassen ohne Bewegung)
        self._stock_click()

        # then: eine Karte liegt offen im Waste
        self.assertIs(game.waste.top().rank, "2")
        self.assertTrue(game.waste.top().face_up)
        self.assertEqual(len(game.stock), 1)

    def should_treat_stock_click_with_movement_as_drag(self):
        # given: ein Stock mit zwei verdeckten Karten
        game = self.win.game
        game.stock.extend(
            [card("♠", "A", face_up=False), card("♥", "2", face_up=False)]
        )

        # when: der Press mit Bewegung losgelassen wird
        self._stock_click(dx=30, dy=10)

        # then: das zählt als Drag — es wird nicht gezogen
        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 2)

    def should_recycle_the_waste_on_empty_stock_click(self):
        # given: ein leerer Stock und ein Waste mit drei Karten
        game = self.win.game
        game.waste.extend([card("♠", "A"), card("♥", "2"), card("♦", "3")])

        # when: der leere Stock geklickt wird
        self._stock_click()

        # then: der Waste ist verdeckt recycelt
        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        self.assertFalse(game.stock.top().face_up)


if __name__ == "__main__":
    unittest.main()
