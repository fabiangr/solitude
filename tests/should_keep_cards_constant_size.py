"""UI: Karten behalten immer dieselbe Größe — unabhängig vom Fenster.

Der Brett-Maßstab ist mit CARD_SCALE fest (die Größe, die die Karten
zuvor im Standardfenster 800×600 hatten): Vergrößern oder Verkleinern
des Fensters ändert die Kartengröße nicht. Das Brett sitzt oben bündig
und wird horizontal zentriert, es bleibt stets vollständig im sichtbaren
Bereich. Unter die Mindestfenstergröße (800×600) wird das Fenster nicht
verkleinert; dort liegt die Spielbarkeitsgrenze. Lässt sich das Fenster
programmatisch nicht verändern (z. B. unter Wayland), springt der Test
über.
"""
import unittest

from ui_support import (  # noqa: E402
    CARD_WIDTH,
    CARD_HEIGHT,
    UIDragTestCase,
    await_condition,
)
from solitude.board_layout import (  # noqa: E402
    BOARD_DESIGN_WIDTH,
    CARD_SCALE,
    board_origin,
)
from solitude.main import MIN_WINDOW_HEIGHT, MIN_WINDOW_WIDTH  # noqa: E402


class TestCardsKeepConstantSize(UIDragTestCase):
    def _viewport(self):
        return self.win.game_area.get_child()

    def _card_size(self):
        """Angezeigte Pixelgröße des ersten Karten-Widgets."""
        widget = self.win.board.entries[0][0]
        return widget.get_width(), widget.get_height()

    def _assert_board_fits(self):
        vp = self._viewport()
        for widget, x, y, _pile in self.win.board.entries:
            px, py = self.win.board.pixel_position(x, y)
            self.assertLessEqual(
                px + round(CARD_WIDTH * self.win.board.scale), vp.get_width()
            )
            self.assertLessEqual(
                py + round(CARD_HEIGHT * self.win.board.scale), vp.get_height()
            )

    def test_window_resize_keeps_card_size(self):
        before_scale = self.win.board.scale
        before_origin = self.win.board.origin
        before_size = self._card_size()
        self.win.set_default_size(1400, 900)
        # Fenster-/Surface-Größe kommen über die Frame-Clock — pollend
        # warten statt feste Pump-Zeiten (unter Last sonst flaky)
        if not await_condition(lambda: self.win.board.origin != before_origin):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        # Maßstab und Kartengröße bleiben; nur der Ursprung wandert
        self.assertAlmostEqual(self.win.board.scale, before_scale)
        self.assertAlmostEqual(self.win.board.scale, CARD_SCALE)
        self.assertEqual(self._card_size(), before_size)
        self.assertEqual(
            self._card_size(),
            (round(CARD_WIDTH * CARD_SCALE), round(CARD_HEIGHT * CARD_SCALE)),
        )
        self._assert_board_fits()

    def test_shrinking_window_keeps_card_size(self):
        start_origin = self.win.board.origin
        self.win.set_default_size(1400, 900)
        if not await_condition(lambda: self.win.board.origin != start_origin):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        big_origin = self.win.board.origin
        size = self._card_size()
        # zurück auf die Mindestgröße: das Brett rückt wieder, Karten bleiben
        self.win.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.assertTrue(
            await_condition(lambda: self.win.board.origin != big_origin),
            "Nach dem Verkleinern muss sich das Brett wieder neu zentrieren",
        )
        self.assertAlmostEqual(self.win.board.scale, CARD_SCALE)
        self.assertEqual(self._card_size(), size)
        self._assert_board_fits()

    def test_board_is_centered_and_top_aligned(self):
        vp = self._viewport()
        scale = self.win.board.scale
        # Ursprung = horizontal zentriert, oben bündig (board_origin)
        self.assertEqual(
            self.win.board.origin,
            board_origin(vp.get_width(), scale),
        )
        # gleichmäßiger Rand links/rechts; oben kein Rand
        origin_x, origin_y = self.win.board.origin
        self.assertAlmostEqual(
            origin_x * 2 + round(BOARD_DESIGN_WIDTH * scale),
            vp.get_width(),
            delta=2,
        )
        self.assertEqual(origin_y, 0)

    def test_window_keeps_minimum_size(self):
        self.win.set_default_size(400, 300)
        self._pump(250)
        # unter die Mindestgröße wird das Fenster nicht verkleinert
        self.assertGreaterEqual(self.win.get_width(), MIN_WINDOW_WIDTH)
        self.assertGreaterEqual(self.win.get_height(), MIN_WINDOW_HEIGHT)
        self._assert_board_fits()


if __name__ == "__main__":
    unittest.main()
