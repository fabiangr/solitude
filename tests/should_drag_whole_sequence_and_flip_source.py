"""UI: Greifen einer Folgekarte zieht die ganze Folge und deckt die Quelle auf."""
import sys
import unittest
from pathlib import Path

_TESTS = str(Path(__file__).resolve().parent)
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

from ui_support import CARD_WIDTH, UIDragTestCase, card  # noqa: E402


class TestSequenceDragAndFlipSource(UIDragTestCase):
    def test_sequence_drag_and_flip_source(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend(
            [
                card("♣", "5", face_up=False),
                card("♠", "8"),
                card("♥", "7"),
                card("♣", "6"),
            ]
        )
        tableau[1].add(card("♥", "9"))
        self._rebuild()

        # Folgekarte ♠8 greifen → ganze Folge [♠8, ♥7, ♦6] zieht
        entry = [e for e in self.win._entries if e[3] is tableau[0]][1]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        # freiliegende Oberkante treffen (nicht das verdeckende oberste Blatt)
        py = (entry[2] + 6) * self.win._scale
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.assertEqual(len(self.win._drag.cards), 3)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertEqual(len(tableau[1]), 4)
        self.assertIs(tableau[1].top().rank, "6")
        self.assertIs(tableau[0].top().rank, "5")
        self.assertTrue(tableau[0].top().face_up, "Quelle muss aufdecken")


if __name__ == "__main__":
    unittest.main()
