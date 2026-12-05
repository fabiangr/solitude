"""UI: Schwebekarten stoßen am Fensterrand an.

Beim Ziehen über den Rand hinaus bleibt die Schwebekarte vollständig
im sichtbaren Bereich — das Brett (Gtk.Fixed) wächst nie über das
Sichtfeld hinaus, und das Loslassen im angeknallten Zustand legt die
Karten regelkonform zurück an die Quelle. Die Folgekarten einer
gezogenen Folge zählen dabei in die Klemmung mit hinein.
"""
import unittest

from ui_support import CARD_WIDTH, CARD_HEIGHT, UIDragTestCase, card


class TestGhostStaysInsideViewport(UIDragTestCase):
    def test_ghost_clamped_when_dragging_beyond_window(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 5000.0, 5000.0)

        drag = self.win._drag
        assert drag is not None
        vp = self.win.game_area.get_child()
        card_w = round(CARD_WIDTH * self.win.board.scale)
        card_h = round(CARD_HEIGHT * self.win.board.scale)
        self.assertGreaterEqual(drag.last_px, 0)
        self.assertGreaterEqual(drag.last_py, 0)
        self.assertLessEqual(drag.last_px, vp.get_width() - card_w)
        self.assertLessEqual(drag.last_py, vp.get_height() - card_h)

        # Loslassen weit außerhalb: Karte kehrt zur Quelle zurück
        self.win._on_drag_end(None, 5000.0, 5000.0)
        self._pump(100)
        self.assertIs(game.tableau[0].top().rank, "A")

    def test_ghost_tail_counts_into_clamp(self):
        game = self.win.game
        pile = game.tableau[1]
        # Klondike-Säule: unten ♠3, darüber ♥2, oben ♠A — die unterste
        # offene Karte anpacken, damit die Folge drei Karten umfasst
        pile.add(card("♠", "3"))
        pile.add(card("♥", "2"))
        pile.add(card("♠", "A"))
        self._rebuild()

        entry = [e for e in self.win.board.entries if e[3] is pile][0]
        _w, x, y, _p = entry
        scale = self.win.board.scale
        # oberer, unverdeckter Streifen der untersten offenen Karte
        px = (x + CARD_WIDTH / 2) * scale
        py = (y + 2) * scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 5000.0, 5000.0)

        drag = self.win._drag
        assert drag is not None
        self.assertEqual(len(drag.cards), 3)
        vp = self.win.game_area.get_child()
        card_h = round(CARD_HEIGHT * self.win.board.scale)
        tail = round((len(drag.cards) - 1) * drag.tail_offset * self.win.board.scale)
        self.assertLessEqual(
            drag.last_py, vp.get_height() - card_h - tail,
            "Schwebekarten-Folge ragt unten über den sichtbaren Bereich",
        )

        # Loslassen weit außerhalb: Folge kehrt zur Quelle zurück
        self.win._on_drag_end(None, 5000.0, 5000.0)
        self._pump(100)
        self.assertIs(pile.top().rank, "A")


if __name__ == "__main__":
    unittest.main()
