"""UI: Bei Folgen zählt die ganze Schwebekarte für die Überlappung."""
import unittest

from ui_support import (
    CARD_WIDTH,
    COLUMN_PITCH,
    TABLEAU_TOP,
    UIDragTestCase,
    card,
)


class TestSequenceCountsWhenLowerCardsOverlap(UIDragTestCase):
    def test_sequence_counts_when_lower_cards_overlap(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♠", "8"), card("♥", "7")])
        tableau[2].add(card("♥", "9"))
        self._rebuild()

        # ♠8 an der freiliegenden Oberkante greifen (nicht das
        # verdeckende oberste Blatt ♥7)
        entry = [e for e in self.win.board.entries if e[3] is tableau[0]][0]
        px = (entry[1] + CARD_WIDTH / 2) * self.win.board.scale
        py = (entry[2] + 6) * self.win.board.scale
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
