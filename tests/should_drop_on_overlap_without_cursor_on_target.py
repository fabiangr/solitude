"""UI: Abgabe zählt Überlappung der Schwebekarte, nicht die Cursor-Position."""
import unittest

from ui_support import COLUMN_PITCH, TABLEAU_TOP, UIDragTestCase, card


class TestDropOnOverlapWithoutCursorOnTarget(UIDragTestCase):
    def test_drop_on_overlap_without_cursor_on_target(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # Schwebekarte ragt unten in den Foundation-Slot (3. Spalte);
        # der Cursor (Kartenmitte) bleibt zwischen den Stapelreihen
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.assertIsNone(
            self.win.board.entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[0].is_empty())


if __name__ == "__main__":
    unittest.main()
