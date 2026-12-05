"""UI: Verdeckte Karten lassen sich nicht greifen."""
import unittest

from ui_support import UIDragTestCase, card


class TestFaceDownCardNotDraggable(UIDragTestCase):
    def test_face_down_card_not_draggable(self):
        game = self.win.game
        tableau = game.tableau[2]
        tableau.extend([card("♣", "5", face_up=False), card("♥", "4")])
        self._rebuild()

        entry = [e for e in self.win.board.entries if e[3] is tableau][0]
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 50, 50)
        self.win._on_drag_end(None, 50, 50)

        self.assertIsNone(self.win._drag)
        self.assertEqual(len(tableau), 2)


if __name__ == "__main__":
    unittest.main()
