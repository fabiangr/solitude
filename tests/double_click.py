# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Doppelklick: Schwellen und Wirkung auf Tableau-/Waste-Karten.

Doppelklick befördert die oberste Karte regelkonform auf die erste
passende Foundation. Ein Doppelklick liegt nur vor, wenn der zweite
Press zeitnah und örtlich nah am ersten liegt. Ohne passendes Ziel,
auf Foundations und auf vergrabenen Karten bleibt alles liegen.
"""
import unittest

from ui_support import CARD_WIDTH, UIDragTestCase, card


class DoubleClickThresholds(UIDragTestCase):
    def should_require_nearby_presses_for_a_double_click(self):
        # given: ♥2 auf Foundation 1, ♥3 auf Säule 1
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()
        px, py = self._center(self._top_entry(game.tableau[0]))

        # when: zweimal gepresst wird — der zweite Press 30 px weiter weg
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)
        self.win.drag.press(px + 30, py)
        self.win.drag.release(0.0, 0.0)

        # then: kein Doppelklick — die Karte bleibt, nichts wird befördert
        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win.drag.state)

    def should_require_a_quick_second_press_for_a_double_click(self):
        # given: ♥2 auf Foundation 1, ♥3 auf Säule 1, ein voriger Press
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()
        px, py = self._center(self._top_entry(game.tableau[0]))
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)

        # when: der vorige Press künstlich altert und erneut gepresst wird
        assert self.win.drag.last_press is not None
        last_time, last_x, last_y = self.win.drag.last_press
        self.win.drag.last_press = (last_time - 10.0, last_x, last_y)
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)

        # then: der verspätete Press zählt nicht als Doppelklick
        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win.drag.state)


class DoubleClickMoves(UIDragTestCase):
    def should_move_tableau_cards_to_a_foundation_on_double_click(self):
        # given: ♥2 auf Foundation 1 und ♥3 auf verdeckter ♣5
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].extend(
            [card("♣", "5", face_up=False), card("♥", "3")]
        )
        self._rebuild()

        # when: ♥3 doppelgeklickt wird
        self._double_click(game.tableau[0])

        # then: sie wandert auf die Foundation, die Quelle deckt auf
        self.assertIs(game.foundations[0].top().rank, "3")
        self.assertTrue(game.tableau[0].top().face_up, "Quelle muss aufdecken")
        self.assertIsNone(self.win.drag.state)

    def should_move_waste_cards_to_a_foundation_on_double_click(self):
        # given: ♦8 auf Foundation 3, ♦9 im Waste
        game = self.win.game
        game.foundations[2].add(card("♦", "8"))
        game.waste.add(card("♦", "9"))
        self._rebuild()

        # when: ♦9 doppelgeklickt wird
        self._double_click(game.waste)

        # then: sie wandert auf die Foundation, der Waste ist leer
        self.assertIs(game.foundations[2].top().rank, "9")
        self.assertTrue(game.waste.is_empty())
        self.assertIsNone(self.win.drag.state)


class DoubleClickKeepsCard(UIDragTestCase):
    def should_keep_the_card_when_no_foundation_fits(self):
        # given: ♠5 auf Säule 1 und leere Foundations
        game = self.win.game
        game.tableau[0].add(card("♠", "5"))
        self._rebuild()

        # when: ♠5 doppelgeklickt und der zweite Press beendet wird
        self._double_click(game.tableau[0])
        self.win.drag.release(0.0, 0.0)

        # then: die Karte bleibt liegen (der Press läuft als Drag aus)
        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "5")
        self.assertIsNone(self.win.drag.state)

    def should_keep_foundation_cards_on_double_click(self):
        # given: ♠A als einzige Karte auf Foundation 1
        game = self.win.game
        game.foundations[0].add(card("♠", "A"))
        self._rebuild()

        # when: das Ass doppelgeklickt wird
        self._double_click(game.foundations[0])
        self.win.drag.release(0.0, 0.0)

        # then: kein Ass-Springen — die Karte bleibt auf der Foundation
        self.assertEqual(len(game.foundations[0]), 1)
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNone(self.win.drag.state)

    def should_keep_buried_cards_on_double_click(self):
        # given: ♥3 unter ♠2 auf Säule 1
        game = self.win.game
        game.tableau[0].extend([card("♥", "3"), card("♠", "2")])
        self._rebuild()

        # when: die verdeckte ♥3 an ihrer freiliegenden Oberkante
        # doppelgeklickt wird
        entry = [e for e in self.win.board.entries if e[3] is game.tableau[0]][0]
        px, py = self.win.board.pixel_position(
            entry[1] + CARD_WIDTH / 2, entry[2] + 6
        )
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)

        # then: vergrabene Karten werden nicht befördert
        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "2")
        self.assertIsNone(self.win.drag.state)


if __name__ == "__main__":
    unittest.main()
