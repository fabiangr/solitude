"""UI: Bei Folgen zählt die ganze Schwebekarte für die Überlappung."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import (  # noqa: E402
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
        entry = [e for e in self.win._entries if e[3] is tableau[0]][0]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        py = (entry[2] + 6) * self.win._scale
        # Folge so weit anheben, dass nur die unterste Karte (♥7) das
        # oberste Blatt des Ziels überlappt; Cursor über leerem Bereich
        dx = 2 * COLUMN_PITCH * self.win._scale
        dy = -TABLEAU_TOP * self.win._scale
        self.assertIsNone(
            self.win._entry_at(px + dx, py + dy),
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
