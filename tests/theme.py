# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Design und Theme: Kontraste sichern, System-Theme live nachziehen.

Die Paletten halten die WCAG-2.2-Schwellen, die für die Spielbarkeit
zählen: Rang und Suit sind Text (4.5:1), Karte gegen Bühne und
Kartenrücken gegen Bühne sind unterscheidbare Flächen (3:1). Karten
bleiben in beiden Varianten Papier — nur Bühne, leere Plätze und
Kartenrücken wechseln, und der Wechsel des System-Themes zieht Palette
und CSS live nach.
"""
import unittest

import gi

gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from ui_support import UIDragTestCase, await_condition  # noqa: E402
from solitude import design  # noqa: E402


class PaletteContrasts(unittest.TestCase):
    def should_meet_contrast_thresholds(self):
        # given: die Paletten beider Themes und ihre Kontrast-Schwellen
        thresholds = (
            # (Vordergrund, Hintergrund, Mindestkontrast)
            ("suit_red_rgb", "card_face_rgb", 4.5),
            ("suit_black_rgb", "card_face_rgb", 4.5),
            ("card_face_rgb", "board_rgb", 3.0),
            ("back_field_rgb", "board_rgb", 3.0),
            ("accent_rgb", "card_face_rgb", 3.0),
        )

        # then: jedes Farbpaar erreicht sein Minimum in beiden Themes
        for theme, palette in (("hell", design.LIGHT), ("dunkel", design.DARK)):
            for foreground, background, minimum in thresholds:
                with self.subTest(theme=theme, pair=foreground):
                    self.assertGreaterEqual(
                        design.contrast_ratio(
                            getattr(palette, foreground),
                            getattr(palette, background),
                        ),
                        minimum,
                    )

    def should_keep_card_tokens_identical_across_themes(self):
        # given: die Paletten beider Themes
        # then: Karten bleiben Papier — nur die Bühne wechselt
        self.assertEqual(design.LIGHT.card_face, design.DARK.card_face)
        self.assertEqual(design.LIGHT.suit_red, design.DARK.suit_red)
        self.assertEqual(design.LIGHT.suit_black, design.DARK.suit_black)
        self.assertNotEqual(design.LIGHT.board, design.DARK.board)

    def should_choose_the_palette_by_theme(self):
        # given: die Palette-Auswahl nach Dark-Flag
        # then: hell → LIGHT, dunkel → DARK
        self.assertIs(design.palette_for_dark(False), design.LIGHT)
        self.assertIs(design.palette_for_dark(True), design.DARK)

    def should_use_the_theme_board_color_in_css(self):
        # given: das Bühnen-CSS je Theme
        # then: es enthält die jeweilige Bühnenfarbe
        self.assertIn(design.LIGHT.board, design.board_css(dark=False))
        self.assertIn(design.DARK.board, design.board_css(dark=True))


class SystemThemeFollow(UIDragTestCase):
    def setUp(self):
        super().setUp()
        self.manager = Adw.StyleManager.get_default()

    def tearDown(self):
        self.manager.set_color_scheme(Adw.ColorScheme.DEFAULT)
        super().tearDown()

    def should_follow_the_system_theme(self):
        # given: die Bühnen-Palette des Fensters
        # when: das System-Theme auf dunkel und wieder hell erzwungen wird
        self.manager.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        followed_dark = await_condition(
            lambda: self.win.board.palette is design.DARK
        )
        self.assertTrue(
            followed_dark, "Dunkles Theme muss die dunkle Palette setzen"
        )
        self.manager.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        followed_light = await_condition(
            lambda: self.win.board.palette is design.LIGHT
        )
        self.assertTrue(
            followed_light, "Helles Theme muss die helle Palette setzen"
        )

        # then: Palette und CSS ziehen live nach
        self.assertTrue(followed_dark)
        self.assertTrue(followed_light)

    def should_keep_the_paper_look_in_both_themes(self):
        # given: das dunkle Theme (erzwungen)
        self.manager.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        self.assertTrue(
            await_condition(lambda: self.win.board.palette is design.DARK)
        )

        # then: Kartenfarbe und Suit-Farben bleiben die Papier-Tokens
        self.assertEqual(
            self.win.board.palette.card_face, design.LIGHT.card_face
        )
        self.assertEqual(
            self.win.board.palette.suit_red, design.LIGHT.suit_red
        )
