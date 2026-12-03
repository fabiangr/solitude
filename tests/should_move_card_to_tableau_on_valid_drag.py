"""UI: Ein zulässiger Drag legt die Karte regelkonform auf der Zielsäule ab."""
import unittest

from ui_support import UIDragTestCase, card


class TestValidMoveToTableau(UIDragTestCase):
    def test_valid_move_to_tableau(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))
        tableau[1].add(card("♥", "9"))
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(tableau[1].top().rank, "8")
        self.assertTrue(tableau[1].top().face_up)
        self.assertTrue(tableau[0].is_empty())


if __name__ == "__main__":
    unittest.main()
