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


class TestDrawFromStock(unittest.TestCase):
    def test_draw_moves_top_card_face_up_to_waste(self):
        game = fresh_game()
        a, b = card("♠", "A"), card("♥", "2")
        game.stock.extend([a, b])  # top = b

        game.draw_from_stock()

        self.assertIs(game.waste.top(), b)
        self.assertTrue(b.face_up)
        self.assertEqual(len(game.stock), 1)
        self.assertIs(game.stock.top(), a)

    def test_draw_flips_waste_top_face_down_on_recycle(self):
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)  # top = ♦3 (zuletzt gezogen)

        game.draw_from_stock()  # Recycling

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        # Recycling kehrt die Reihenfolge um: die zuerst gezogene Karte
        # wird beim nächsten Zug wieder zuerst gezogen
        self.assertIs(game.stock.top(), waste[0])
        self.assertFalse(game.stock.top().face_up)

    def test_recycle_repeats_draw_order(self):
        game = fresh_game()
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        game.waste.extend(waste)
        game.draw_from_stock()  # Recycling
        game.draw_from_stock()  # erster Zug des neuen Zyklus

        self.assertIs(game.waste.top(), waste[0])

    def test_draw_keeps_recycled_cards_hidden(self):
        game = fresh_game()
        game.waste.extend([card("♠", "A"), card("♥", "2")])
        game.draw_from_stock()  # Recycling
        game.draw_from_stock()  # zieht ♠A wieder offen

        self.assertIs(game.waste.top().suit, "♠")
        self.assertTrue(game.waste.top().face_up)
        # die verbleibende recycelte Karte bleibt verdeckt
        self.assertFalse(list(game.stock)[0].face_up)

    def test_draw_with_both_empty_does_nothing(self):
        game = fresh_game()

        game.draw_from_stock()

        self.assertTrue(game.stock.is_empty())
        self.assertTrue(game.waste.is_empty())

    def test_draw_and_play_from_waste(self):
        """Integration: Ziehen und die gezogene Karte ausspielen."""
        game = fresh_game()
        game.stock.extend([card("♦", "A"), card("♥", "7")])
        game.draw_from_stock()

        seq = game.take_sequence(game.waste, game.waste.top())
        self.assertEqual(len(seq), 1)

        tableau = game.tableau[0]
        tableau.add(card("♠", "8"))
        self.assertTrue(game.can_drop(tableau, seq))
        self.assertTrue(game.drop_cards(tableau, seq))
        self.assertTrue(tableau.top().face_up)


class TestStockClick(UIDragTestCase):
    def test_stock_click_draws_card(self):
        game = self.win.game
        game.stock.extend(
            [card("♠", "A", face_up=False), card("♥", "2", face_up=False)]
        )

        self._stock_click()

        self.assertIs(game.waste.top().rank, "2")
        self.assertTrue(game.waste.top().face_up)
        self.assertEqual(len(game.stock), 1)

    def test_stock_click_with_movement_does_not_draw(self):
        game = self.win.game
        game.stock.extend(
            [card("♠", "A", face_up=False), card("♥", "2", face_up=False)]
        )

        self._stock_click(dx=30, dy=10)

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 2)

    def test_stock_click_recycles_waste(self):
        game = self.win.game
        game.waste.extend([card("♠", "A"), card("♥", "2"), card("♦", "3")])

        self._stock_click()

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        self.assertFalse(game.stock.top().face_up)


if __name__ == "__main__":
    unittest.main()
