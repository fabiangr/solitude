"""Mechanik: fit_scale, offset_budget und pile_offsets halten das Brett im Rahmen.

Der Maßstab passt den Brett-Grundriss min-fit in den verfügbaren
Bereich; der Rundungspuffer stellt sicher, dass die auf Pixel gerundeten
Kartenkanten nie über den Bereich hinausragen (sonst würde am Rand eine
Kartenkante abgeschnitten). Das Offset-Budget leitet sich aus dem
wirklich sichtbaren Bereich ab — zusätzlicher Fensterplatz kommt den
Säulen zugute. pile_offsets staucht weiterwachsende Säulen in dieses
Budget, verdeckte Karten dabei stärker als offene, damit keine Karte
über den Rand ragt.
"""
import unittest

from solitude.board_layout import (
    BOARD_DESIGN_HEIGHT,
    BOARD_DESIGN_WIDTH,
    CARD_HEIGHT,
    CARD_WIDTH,
    DESIGN_OFFSET_BUDGET,
    FACE_DOWN_MIN,
    FACE_DOWN_OFFSET,
    FACE_UP_OFFSET,
    FIT_SLACK_PX,
    fit_scale,
    offset_budget,
    pile_offsets,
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


class TestOffsetBudget(unittest.TestCase):
    def test_budget_stays_at_or_above_design_baseline(self):
        # fit_scale staucht den Grundriss nie unter seine Höhe → das
        # Budget fällt nie unter den Wert der Startverteilung
        sizes = ((800, 600), (1200, 900), (500, 400), (640, 480), (900, 1400))
        for width, height in sizes:
            with self.subTest(width=width, height=height):
                scale = fit_scale(
                    width, height, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT
                )
                self.assertGreaterEqual(
                    offset_budget(height, scale),
                    DESIGN_OFFSET_BUDGET - 1e-9,
                )

    def test_taller_window_grows_budget(self):
        # breitenlimitiertes Fenster: zusätzliche Höhe kommt den Säulen zugute
        scale = fit_scale(800, 600, BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT)
        self.assertGreater(offset_budget(900, scale), offset_budget(600, scale))


class TestPileOffsets(unittest.TestCase):
    def test_starting_piles_keep_natural_offsets(self):
        # Startverteilung: 6 verdeckte + 1 offene Karte → natürliche Versätze
        self.assertEqual(
            pile_offsets(6, 1, DESIGN_OFFSET_BUDGET),
            (FACE_DOWN_OFFSET, FACE_UP_OFFSET),
        )

    def test_two_open_cards_still_fit_naturally(self):
        self.assertEqual(
            pile_offsets(6, 2, DESIGN_OFFSET_BUDGET),
            (FACE_DOWN_OFFSET, FACE_UP_OFFSET),
        )

    def test_hidden_cards_squeeze_first(self):
        # Rücken rücken enger, solange die offenen Karten natürlich passen
        down, up = pile_offsets(6, 3, DESIGN_OFFSET_BUDGET)
        self.assertLess(down, FACE_DOWN_OFFSET)
        self.assertEqual(up, FACE_UP_OFFSET)

    def test_open_cards_squeeze_only_after_hidden_floor(self):
        down, up = pile_offsets(6, 6, DESIGN_OFFSET_BUDGET)
        self.assertEqual(down, FACE_DOWN_MIN)
        self.assertLess(up, FACE_UP_OFFSET)
        self.assertGreater(up, down)  # offene Karten bleiben weiter auseinander

    def test_piles_without_hidden_cards_squeeze_only_open_cards(self):
        down, up = pile_offsets(0, 8, DESIGN_OFFSET_BUDGET)
        self.assertEqual(down, FACE_DOWN_OFFSET)  # bedeutungslos: keine Rücken
        self.assertLess(up, FACE_UP_OFFSET)

    def test_larger_budget_keeps_natural_offsets(self):
        # hohes Fenster: zusätzliche Höhe entspannt — keine Stauchung
        self.assertEqual(
            pile_offsets(6, 6, 3 * DESIGN_OFFSET_BUDGET),
            (FACE_DOWN_OFFSET, FACE_UP_OFFSET),
        )

    def test_every_pile_shape_stays_within_budget(self):
        for face_down in range(7):           # Klondike: höchstens 6 verdeckt
            for open_count in range(1, 20):  # offene Folge Ass bis König
                with self.subTest(face_down=face_down, open=open_count):
                    down, up = pile_offsets(
                        face_down, open_count, DESIGN_OFFSET_BUDGET
                    )
                    span = face_down * down + (open_count - 1) * up
                    self.assertLessEqual(span, DESIGN_OFFSET_BUDGET + 1e-9)
                    self.assertLessEqual(down, FACE_DOWN_OFFSET)
                    self.assertLessEqual(up, FACE_UP_OFFSET)
                    if face_down:
                        self.assertLessEqual(down, up)


if __name__ == "__main__":
    unittest.main()
