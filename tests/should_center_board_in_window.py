"""Mechanik: board_origin, offset_budget und pile_offsets halten das Brett im Rahmen.

Das Brett hat mit CARD_SCALE die feste Größe, die die min-fit-Skalierung
zuvor im Standardfenster 800×600 ergab; board_origin zentriert es
horizontal und setzt es oben bündig an (bei schmaleren Bereichen auf 0
geklemmt). Das Offset-Budget leitet sich aus dem wirklich sichtbaren
Platz unterhalb des Bretts ab — zusätzlicher Fensterplatz kommt den
Säulen zugute. pile_offsets staucht weiterwachsende Säulen in dieses
Budget, verdeckte Karten dabei stärker als offene, damit keine Karte
über den Rand ragt.
"""
import unittest

from solitude.board_layout import (
    BOARD_DESIGN_HEIGHT,
    BOARD_DESIGN_WIDTH,
    BOARD_MARGINS,
    BOARD_PADDING,
    CARD_SCALE,
    DESIGN_OFFSET_BUDGET,
    FACE_DOWN_MIN,
    FACE_DOWN_OFFSET,
    FACE_UP_OFFSET,
    MIN_WINDOW_WIDTH,
    board_origin,
    offset_budget,
    pile_offsets,
)


class TestBoardOrigin(unittest.TestCase):
    def test_centers_board_horizontally(self):
        width = 1000
        origin_x, origin_y = board_origin(width, CARD_SCALE)
        board_w = round(BOARD_DESIGN_WIDTH * CARD_SCALE)
        # gleichmäßiger Rand links/rechts, Brett oben bündig
        self.assertAlmostEqual(origin_x * 2 + board_w, width, delta=2)
        self.assertEqual(origin_y, 0)

    def test_clamps_to_zero_when_area_is_smaller(self):
        # schmaler Bereich: Ursprung bleibt 0, der Bereich clippt lediglich
        self.assertEqual(board_origin(100, CARD_SCALE), (0, 0))

    def test_minimum_window_fits_the_board(self):
        # Mindestfenster abzüglich Fenster-Chrome (HeaderBar, Ränder,
        # Innenabstand) — das Brett passt vollständig hinein
        viewport_w = (MIN_WINDOW_WIDTH - 2 * BOARD_MARGINS - 2 * BOARD_PADDING)
        viewport_h = 480  # konservativ: 600 − HeaderBar − Ränder
        board_w = BOARD_DESIGN_WIDTH * CARD_SCALE
        board_h = BOARD_DESIGN_HEIGHT * CARD_SCALE
        self.assertLessEqual(board_w, viewport_w - 1)
        self.assertLessEqual(board_h, viewport_h - 1)


class TestOffsetBudget(unittest.TestCase):
    def test_budget_stays_at_or_above_design_baseline(self):
        # Mindestfenster und größer: Das Budget reicht stets für die
        # Ansprüche der Startverteilung (DESIGN_OFFSET_BUDGET)
        for height in (480, 497, 700, 900, 1400):
            with self.subTest(height=height):
                self.assertGreaterEqual(
                    offset_budget(height, CARD_SCALE),
                    DESIGN_OFFSET_BUDGET - 1e-9,
                )

    def test_taller_window_grows_budget(self):
        # zusätzliche Höhe kommt den Säulen zugute (Brett oben bündig)
        self.assertGreater(
            offset_budget(900, CARD_SCALE), offset_budget(600, CARD_SCALE)
        )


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
