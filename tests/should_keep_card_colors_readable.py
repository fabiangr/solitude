"""Design: Kartenfarben und Bühne bleiben in beiden Themes lesbar.

Prüft die Design-Tokens aus design.py gegen die WCAG-2.2-Schwellen, die für
die Spielbarkeit zählen: Rang und Suit sind Text (4.5:1), Karte gegen Bühne
und Kartenrücken gegen Bühne sind unterscheidbare Flächen (3:1).
"""
import unittest

import helpers  # noqa: F401  (legt src/ auf den Suchpfad; GTK-frei)
from solitude import design


class TestCardColorsStayReadable(unittest.TestCase):
    def test_suit_colors_reach_text_contrast_on_paper(self):
        for theme, palette in (("hell", design.LIGHT), ("dunkel", design.DARK)):
            with self.subTest(theme=theme):
                self.assertGreaterEqual(
                    design.contrast_ratio(
                        palette.suit_red_rgb, palette.card_face_rgb
                    ), 4.5
                )
                self.assertGreaterEqual(
                    design.contrast_ratio(
                        palette.suit_black_rgb, palette.card_face_rgb
                    ), 4.5
                )

    def test_cards_stand_out_from_board(self):
        for theme, palette in (("hell", design.LIGHT), ("dunkel", design.DARK)):
            with self.subTest(theme=theme):
                self.assertGreaterEqual(
                    design.contrast_ratio(
                        palette.card_face_rgb, palette.board_rgb
                    ), 3.0
                )

    def test_card_back_stands_out_from_board(self):
        for theme, palette in (("hell", design.LIGHT), ("dunkel", design.DARK)):
            with self.subTest(theme=theme):
                self.assertGreaterEqual(
                    design.contrast_ratio(
                        palette.back_field_rgb, palette.board_rgb
                    ), 3.0
                )

    def test_accent_ring_is_visible_on_paper(self):
        """Der Ring ums Ablageziel ist ein Flächen-Signal (3:1 zu Papier)."""
        for theme, palette in (("hell", design.LIGHT), ("dunkel", design.DARK)):
            with self.subTest(theme=theme):
                self.assertGreaterEqual(
                    design.contrast_ratio(
                        palette.accent_rgb, palette.card_face_rgb
                    ), 3.0
                )

    def test_cards_stay_paper_in_both_themes(self):
        """Nur die Bühne wechselt: Karten behalten Papier und Suit-Farben."""
        self.assertEqual(design.LIGHT.card_face, design.DARK.card_face)
        self.assertEqual(design.LIGHT.suit_red, design.DARK.suit_red)
        self.assertEqual(design.LIGHT.suit_black, design.DARK.suit_black)
        self.assertNotEqual(design.LIGHT.board, design.DARK.board)

    def test_palette_choice_follows_theme(self):
        self.assertIs(design.palette_for_dark(False), design.LIGHT)
        self.assertIs(design.palette_for_dark(True), design.DARK)

    def test_board_css_uses_theme_board_color(self):
        self.assertIn(design.LIGHT.board, design.board_css(dark=False))
        self.assertIn(design.DARK.board, design.board_css(dark=True))


if __name__ == "__main__":
    unittest.main()
