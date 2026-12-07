"""Design: Kartenfarben und Bühne bleiben in beiden Themes lesbar.

Prüft die Design-Tokens aus design.py gegen die WCAG-2.2-Schwellen, die für
die Spielbarkeit zählen: Rang und Suit sind Text (4.5:1), Karte gegen Bühne
und Kartenrücken gegen Bühne sind unterscheidbare Flächen (3:1).
"""
import unittest

import helpers  # noqa: F401  (legt src/ auf den Suchpfad; GTK-frei)
from solitude import design


class TestCardColorsStayReadable(unittest.TestCase):
    def test_palette_meets_contrast_thresholds(self):
        """Suits sind Text (4.5:1), Karte, Rücken und Ring sind Flächen (3:1)."""
        thresholds = (
            # (Vordergrund, Hintergrund, Mindestkontrast)
            ("suit_red_rgb", "card_face_rgb", 4.5),
            ("suit_black_rgb", "card_face_rgb", 4.5),
            ("card_face_rgb", "board_rgb", 3.0),
            ("back_field_rgb", "board_rgb", 3.0),
            ("accent_rgb", "card_face_rgb", 3.0),
        )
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
