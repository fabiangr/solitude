"""Mechanik: fit_scale und face_up_offset halten das Brett im Rahmen.

Der Maßstab passt den Brett-Grundriss min-fit in den verfügbaren
Bereich; der Rundungspuffer stellt sicher, dass die auf Pixel gerundeten
Kartenkanten nie über den Bereich hinausragen (sonst würde am Rand eine
Kartenkante abgeschnitten). face_up_offset staucht weiterwachsende
Säulen in den festen Grundriss, damit nichts über den Fensterrand ragt.
"""
import unittest

from solitude.board_layout import (
    BOARD_DESIGN_HEIGHT,
    BOARD_DESIGN_WIDTH,
    CARD_HEIGHT,
    CARD_WIDTH,
    FACE_DOWN_OFFSET,
    FACE_UP_OFFSET,
    FIT_SLACK_PX,
    TABLEAU_TOP,
    face_up_offset,
    fit_scale,
)


class TestFitScale(unittest.TestCase):
    def test_fits_scaled_board_into_available_area(self):
        for width, height in ((800, 600), (1200, 900), (500, 400), (640, 480)):
            with self.subTest(width=width, height=height):
                scale = fit_scale(
                    width, height, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT
                )
                # gerundete rechte/untere Kante der randnächsten Karte
                right = (round((BOARD_DESIGN_WIDTH - CARD_WIDTH) * scale)
                         + round(CARD_WIDTH * scale))
                bottom = (round((BOARD_DESIGN_HEIGHT - CARD_HEIGHT) * scale)
                          + round(CARD_HEIGHT * scale))
                self.assertLessEqual(right, width)
                self.assertLessEqual(bottom, height)

    def test_smaller_area_yields_smaller_scale(self):
        big = fit_scale(1200, 900, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT)
        small = fit_scale(500, 400, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT)
        self.assertLess(small, big)

    def test_rounding_slack_prevents_exact_fit_overflow(self):
        # Bereich exakt 2×Grundriss breit: ohne Puffer würde die gerundete
        # Kante auf 2×design + 1 Pixel hinauslaufen
        scale = fit_scale(
            2 * BOARD_DESIGN_WIDTH, 10 ** 6, BOARD_DESIGN_WIDTH, 10 ** 6
        )
        self.assertLess(scale, 2.0)
        self.assertGreater(scale, 2.0 - 2 * FIT_SLACK_PX)


class TestFaceUpOffset(unittest.TestCase):
    def test_starting_piles_keep_full_offset(self):
        # Startverteilung: 6 verdeckte + 1 offene Karte → voller Versatz
        self.assertEqual(face_up_offset(1, 6), FACE_UP_OFFSET)

    def test_two_open_cards_still_fit_exactly(self):
        self.assertEqual(face_up_offset(2, 6), FACE_UP_OFFSET)

    def test_growing_piles_shrink_offset(self):
        pitch = face_up_offset(13, 6)
        self.assertLess(pitch, FACE_UP_OFFSET)
        self.assertGreater(pitch, 0)

    def test_every_pile_shape_stays_within_board_design(self):
        for face_down in range(7):        # Klondike: höchstens 6 verdeckt
            for open_count in range(1, 20):
                with self.subTest(face_down=face_down, open=open_count):
                    pitch = face_up_offset(open_count, face_down)
                    height = (TABLEAU_TOP
                              + face_down * FACE_DOWN_OFFSET
                              + (open_count - 1) * pitch
                              + CARD_HEIGHT)
                    self.assertLessEqual(height, BOARD_DESIGN_HEIGHT)


if __name__ == "__main__":
    unittest.main()
