"""Doppelklick: Schwellen und Wirkung auf Tableau-/Waste-Karten.

Doppelklick befördert die oberste Karte regelkonform auf die erste
passende Foundation. Ein Doppelklick liegt nur vor, wenn der zweite
Press zeitnah und örtlich nah am ersten liegt. Ohne passendes Ziel,
auf Foundations und auf vergrabenen Karten bleibt alles liegen.
"""
import unittest

from ui_support import CARD_WIDTH, UIDragTestCase, card


class TestDoubleClickThresholds(UIDragTestCase):
    def test_double_click_requires_nearby_presses(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px + 30, py)  # zu weit weg
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)

    def test_double_click_requires_quick_second_press(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        # vorigen Press künstlich altern: der zweite zählt nicht mehr
        assert self.win._last_press is not None
        last_time, last_x, last_y = self.win._last_press
        self.win._last_press = (last_time - 10.0, last_x, last_y)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)


class TestDoubleClickMoves(UIDragTestCase):
    def test_double_click_moves_tableau_card_to_foundation(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].extend(
            [card("♣", "5", face_up=False), card("♥", "3")]
        )
        self._rebuild()

        self._double_click(game.tableau[0])

        self.assertIs(game.foundations[0].top().rank, "3")
        self.assertTrue(game.tableau[0].top().face_up, "Quelle muss aufdecken")
        self.assertIsNone(self.win._drag)

    def test_double_click_moves_waste_card_to_foundation(self):
        game = self.win.game
        game.foundations[2].add(card("♦", "8"))
        game.waste.add(card("♦", "9"))
        self._rebuild()

        self._double_click(game.waste)

        self.assertIs(game.foundations[2].top().rank, "9")
        self.assertTrue(game.waste.is_empty())
        self.assertIsNone(self.win._drag)


class TestDoubleClickLeavesCard(UIDragTestCase):
    def test_double_click_without_fitting_foundation_does_nothing(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "5"))
        self._rebuild()

        self._double_click(game.tableau[0])
        # zweiter Press mündet nach fehlgeschlagener Auto-Ablage im Drag
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "5")
        self.assertIsNone(self.win._drag)

    def test_double_click_on_foundation_card_does_nothing(self):
        game = self.win.game
        game.foundations[0].add(card("♠", "A"))
        self._rebuild()

        self._double_click(game.foundations[0])
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertEqual(len(game.foundations[0]), 1)
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNone(self.win._drag)

    def test_double_click_on_buried_card_does_nothing(self):
        game = self.win.game
        game.tableau[0].extend([card("♥", "3"), card("♠", "2")])
        self._rebuild()

        # freiliegende Oberkante von ♥3 treffen (♠2 verdeckt den Rest)
        entry = [e for e in self.win.board.entries if e[3] is game.tableau[0]][0]
        px, py = self.win.board.pixel_position(
            entry[1] + CARD_WIDTH / 2, entry[2] + 6
        )
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "2")
        self.assertIsNone(self.win._drag)


if __name__ == "__main__":
    unittest.main()
