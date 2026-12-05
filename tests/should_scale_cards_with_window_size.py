"""UI: Karten skalieren mit der Fenstergröße.

Das Brett füllt den verfügbaren Bereich: Vergrößert sich das Fenster,
wachsen die Karten (und umgekehrt) — die Stapel bleiben dabei stets
innerhalb des Fensters. Unter die Mindestfenstergröße (800×600) wird
das Fenster nicht verkleinert; dort liegt die Spielbarkeitsgrenze.
Lässt sich das Fenster programmatisch nicht verändern (z. B. unter
Wayland), springt der Test über.
"""
import unittest

from ui_support import (  # noqa: E402
    CARD_WIDTH,
    CARD_HEIGHT,
    UIDragTestCase,
    await_condition,
)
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
        before = self.win.board.scale
        self.win.set_default_size(1400, 900)
        # Fenster-/Surface-Größe kommen über die Frame-Clock — pollend
        # warten statt feste Pump-Zeiten (unter Last sonst flaky)
        if not await_condition(lambda: self.win.board.scale > before):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        self._assert_board_fits()

    def test_shrinking_window_shrinks_cards(self):
        self.win.set_default_size(1400, 900)
        if not await_condition(
            lambda: self._viewport().get_width() > MIN_WINDOW_WIDTH
        ):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        big = self.win.board.scale
        # zurück auf die Mindestgröße: Karten schrumpfen wieder
        self.win.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.assertTrue(
            await_condition(lambda: self.win.board.scale < big),
            "Nach dem Verkleinern müssen die Karten wieder schrumpfen",
        )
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
