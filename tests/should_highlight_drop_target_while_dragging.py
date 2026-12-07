"""UI: Beim Ziehen markiert ein Akzentring das gültige Ablageziel.

Rückmeldung nach HIG („Systemstatus sichtbar“): Schon vor dem Loslassen ist
erkennbar, wo die Karten landen. Nur ein Stapel ist markiert, und die
Markierung endet mit dem Zug.
"""
import unittest

from ui_support import UIDragTestCase, card


class TestDropTargetHighlight(UIDragTestCase):
    def _highlighted(self):
        return [entry[3] for entry in self.win.board.entries if entry[0].highlight]

    def test_valid_target_is_highlighted_while_dragging(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        self._drag_to_foundation(game.tableau[0])

        self.assertEqual(self._highlighted(), [game.foundations[0]])

    def test_dragging_over_empty_space_highlights_nothing(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 200, 300)

        self.assertEqual(self._highlighted(), [])

    def test_highlight_ends_with_the_move(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        dx, dy = self._drag_to_foundation(game.tableau[0])
        self.win._on_drag_end(None, dx, dy)

        self.assertEqual(self._highlighted(), [])


if __name__ == "__main__":
    unittest.main()
