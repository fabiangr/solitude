"""UI: Ausufernde Säulen bleiben im Fenster.

Eine über die Startverteilung hinauswachsende Säule staucht ihre
offenen Karten, statt den Karten-Maßstab zu verändern: Alle Karten
bleiben innerhalb des sichtbaren Bereichs, und der Maßstab hängt
ausschließlich von der Fenstergröße ab. Das Spielfeld zeichnet
niemals Scrollbalken (EXTERNAL-Richtlinie).
"""
from __future__ import annotations

import unittest

from gi.repository import Gtk  # noqa: E402  (ui_support lädt die Bindings)

from ui_support import CARD_WIDTH, CARD_HEIGHT, UIDragTestCase, card  # noqa: E402
from solitude.game import Game  # noqa: E402
from solitude.board_layout import (  # noqa: E402
    BOARD_DESIGN_HEIGHT,
    BOARD_DESIGN_WIDTH,
    fit_scale,
)


class TestLongPilesStayInside(UIDragTestCase):
    def _build_long_pile(self, face_down: int, open_count: int):
        game = self.win.game
        pile = game.tableau[0]
        for index in range(face_down):
            pile.add(card("♠", Game.RANKS[index], face_up=False))
        for index in range(open_count):
            pile.add(card("♥", Game.RANKS[index]))
        self._rebuild()
        return pile

    def _assert_board_fits_visible_area(self):
        vp = self.win.game_area.get_child()
        scale = self.win.board.scale
        for widget, x, y, _pile in self.win.board.entries:
            self.assertLessEqual(
                round(x * scale) + round(CARD_WIDTH * scale), vp.get_width(),
                "Karte ragt rechts über den sichtbaren Bereich hinaus",
            )
            self.assertLessEqual(
                round(y * scale) + round(CARD_HEIGHT * scale), vp.get_height(),
                "Karte ragt unten über den sichtbaren Bereich hinaus",
            )

    def test_classic_layout_fits_visible_area(self):
        self.win.game.new_game()
        self.win.refresh_ui()
        self._pump(80)
        self._assert_board_fits_visible_area()

    def test_grown_pile_stays_within_visible_area(self):
        self._build_long_pile(face_down=6, open_count=13)  # 19 Karten
        self._assert_board_fits_visible_area()

    def test_cards_keep_window_driven_scale(self):
        before = self.win.board.scale
        self._build_long_pile(face_down=6, open_count=13)
        # Maßstab unverändert: Nur die Fenstergröße bestimmt die Kartengröße
        self.assertAlmostEqual(self.win.board.scale, before)
        width = self.win.game_area.get_width()
        height = self.win.game_area.get_height()
        self.assertAlmostEqual(
            self.win.board.scale,
            fit_scale(width, height, BOARD_DESIGN_WIDTH,
                      BOARD_DESIGN_HEIGHT),
        )

    def test_board_area_never_shows_scrollbars(self):
        h_policy, v_policy = self.win.game_area.get_policy()
        self.assertEqual(h_policy, Gtk.PolicyType.EXTERNAL)
        self.assertEqual(v_policy, Gtk.PolicyType.EXTERNAL)


if __name__ == "__main__":
    unittest.main()
