"""Ablage per optischer Überlappung der Schwebekarten.

Maßgeblich ist die überdeckte Fläche, nicht die Cursor-Position: Von
mehreren überlappten Stapeln gewinnt der größte regelkonforme; Stock
und Waste ziehen nie (dorthin wird nicht abgelegt), bei Folgen zählt
die ganze Schwebekarten-Folge.
"""
import unittest

from ui_support import (
    CARD_WIDTH,
    COLUMN_PITCH,
    TABLEAU_TOP,
    UIDragTestCase,
    card,
)


class TestOverlapDropTarget(UIDragTestCase):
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

    def test_overlap_prefers_matching_pile(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (80 - TABLEAU_TOP) * self.win.board.scale
        hit = self.win.board.entry_at(px + dx, py + dy)
        assert hit is not None
        self.assertIs(
            hit[3], game.tableau[3],
            "Vorbedingung: Cursor liegt auf dem unpassenden Slot",
        )

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[3].is_empty())


class TestOverlapRejectsNonTarget(UIDragTestCase):
    def test_overlap_with_non_target_pile_restores(self):
        game = self.win.game
        game.waste.add(card("♦", "5"))
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # ♠8 in den Waste schieben (dorthin wird nie abgelegt)
        dx = COLUMN_PITCH * self.win.board.scale
        dy = (40 - TABLEAU_TOP) * self.win.board.scale

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIsNone(self.win._drag)
        self.assertIs(game.tableau[0].top().rank, "8")
        self.assertIs(game.waste.top().rank, "5")


class TestOverlapCountsWholeSequence(UIDragTestCase):
    def test_sequence_counts_when_lower_cards_overlap(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♠", "8"), card("♥", "7")])
        tableau[2].add(card("♥", "9"))
        self._rebuild()

        # ♠8 an der freiliegenden Oberkante greifen (nicht das
        # verdeckende oberste Blatt ♥7)
        entry = [e for e in self.win.board.entries if e[3] is tableau[0]][0]
        px, py = self.win.board.pixel_position(
            entry[1] + CARD_WIDTH / 2, entry[2] + 6
        )
        # Folge so weit anheben, dass nur die unterste Karte (♥7) das
        # oberste Blatt des Ziels überlappt; Cursor über leerem Bereich
        dx = 2 * COLUMN_PITCH * self.win.board.scale
        dy = -TABLEAU_TOP * self.win.board.scale
        self.assertIsNone(
            self.win.board.entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.assertEqual(len(self.win._drag.cards), 2)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertEqual(len(tableau[2]), 3)
        self.assertIs(tableau[2].top().rank, "7")
        self.assertTrue(tableau[0].is_empty())


if __name__ == "__main__":
    unittest.main()
