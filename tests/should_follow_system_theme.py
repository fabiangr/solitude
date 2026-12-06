"""UI: Der Wechsel des System-Themes zieht Palette und CSS der Bühne nach.

Die Karten bleiben in beiden Varianten Papier — nur Bühne, leere Plätze und
Kartenrücken wechseln. Der Test erzwingt die Varianten über den
Adw.StyleManager und stellt am Ende das Folgen des System-Themes wieder her.
"""
import unittest

import gi

gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from ui_support import UIDragTestCase, await_condition  # noqa: E402
from solitude import design  # noqa: E402


class TestThemeIsFollowed(UIDragTestCase):
    def setUp(self):
        super().setUp()
        self.manager = Adw.StyleManager.get_default()

    def tearDown(self):
        self.manager.set_color_scheme(Adw.ColorScheme.DEFAULT)
        super().tearDown()

    def test_board_palette_follows_system_theme(self):
        self.manager.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        self.assertTrue(
            await_condition(lambda: self.win.board.palette is design.DARK),
            "Dunkles Theme muss die dunkle Palette setzen",
        )

        self.manager.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        self.assertTrue(
            await_condition(lambda: self.win.board.palette is design.LIGHT),
            "Helles Theme muss die helle Palette setzen",
        )

    def test_cards_keep_their_paper_look_in_both_themes(self):
        """Nur die Bühne wechselt: Kartenfarbe und Suit-Farben bleiben."""
        for scheme, expected in (
            (Adw.ColorScheme.FORCE_DARK, design.DARK),
            (Adw.ColorScheme.FORCE_LIGHT, design.LIGHT),
        ):
            with self.subTest(scheme=scheme):
                self.manager.set_color_scheme(scheme)
                self.assertTrue(
                    await_condition(
                        lambda: self.win.board.palette is expected
                    )
                )
                self.assertEqual(
                    self.win.board.palette.card_face, design.LIGHT.card_face
                )
                self.assertEqual(
                    self.win.board.palette.suit_red, design.LIGHT.suit_red
                )


if __name__ == "__main__":
    unittest.main()
