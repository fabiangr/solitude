"""UI: Karten skalieren mit der Fenstergröße.

Das Brett füllt den verfügbaren Bereich: Vergrößert sich das Fenster,
wachsen die Karten (und umgekehrt) — die Stapel bleiben dabei stets
innerhalb des Fensters. Unter die Mindestfenstergröße (800×600) wird
das Fenster nicht verkleinert; dort liegt die Spielbarkeitsgrenze.
Lässt sich das Fenster programmatisch nicht verändern (z. B. unter
Wayland), springt der Test über.
"""
import unittest

from ui_support import CARD_WIDTH, CARD_HEIGHT, UIDragTestCase
from solitude.main import MIN_WINDOW_HEIGHT, MIN_WINDOW_WIDTH


class TestCardsScaleWithWindow(UIDragTestCase):
    def _viewport(self):
        return self.win.game_area.get_child()

    def _assert_board_fits(self):
        vp = self._viewport()
        scale = self.win.board.scale
        for widget, x, y, _pile in self.win.board.entries:
            self.assertLessEqual(
                round(x * scale) + round(CARD_WIDTH * scale), vp.get_width()
            )
            self.assertLessEqual(
                round(y * scale) + round(CARD_HEIGHT * scale), vp.get_height()
            )

    def test_growing_window_grows_cards(self):
        vp = self._viewport()
        before = (self.win.board.scale, vp.get_width(), vp.get_height())
        self.win.set_default_size(1400, 900)
        self._pump(250)
        if (vp.get_width(), vp.get_height()) == before[1:]:
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        self.assertGreater(self.win.board.scale, before[0])
        self._assert_board_fits()

    def test_shrinking_window_shrinks_cards(self):
        vp = self._viewport()
        before = (self.win.board.scale, vp.get_width(), vp.get_height())
        self.win.set_default_size(1400, 900)
        self._pump(250)
        if (vp.get_width(), vp.get_height()) == before[1:]:
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        big = self.win.board.scale
        # zurück auf die Mindestgröße: Karten schrumpfen wieder
        self.win.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self._pump(250)
        self.assertLess(self.win.board.scale, big)
        self._assert_board_fits()

    def test_window_keeps_minimum_size(self):
        self.win.set_default_size(400, 300)
        self._pump(250)
        # unter die Mindestgröße wird das Fenster nicht verkleinert
        self.assertGreaterEqual(self.win.get_width(), MIN_WINDOW_WIDTH)
        self.assertGreaterEqual(self.win.get_height(), MIN_WINDOW_HEIGHT)
        self._assert_board_fits()


if __name__ == "__main__":
    unittest.main()
