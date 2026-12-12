# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Brett-Geometrie: Platzierung, Zentrierung und Säulen-Versätze.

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


class BoardOrigin(unittest.TestCase):
    def should_center_the_board_horizontally(self):
        # given: ein sichtbarer Bereich von 1000 px Breite
        width = 1000

        # when: der Brett-Ursprung berechnet wird
        origin_x, origin_y = board_origin(width)
        board_w = round(BOARD_DESIGN_WIDTH * CARD_SCALE)

        # then: gleichmäßiger Rand links/rechts, das Brett sitzt oben bündig
        self.assertAlmostEqual(origin_x * 2 + board_w, width, delta=2)
        self.assertEqual(origin_y, 0)

    def should_clamp_the_origin_for_smaller_areas(self):
        # given: ein Bereich, der schmaler als das Brett ist
        # when: der Ursprung berechnet wird
        origin_x, origin_y = board_origin(100)

        # then: er bleibt bei 0 — der Bereich clippt lediglich die Ränder
        self.assertEqual((origin_x, origin_y), (0, 0))

    def should_fit_the_board_into_the_minimum_window(self):
        # given: der sichtbare Bereich des Mindestfensters (abzüglich
        # HeaderBar, Rändern und Innenabstand)
        viewport_w = MIN_WINDOW_WIDTH - 2 * BOARD_MARGINS - 2 * BOARD_PADDING
        viewport_h = 480  # konservativ: 600 − HeaderBar − Ränder
        board_w = BOARD_DESIGN_WIDTH * CARD_SCALE
        board_h = BOARD_DESIGN_HEIGHT * CARD_SCALE

        # then: das Brett passt vollständig hinein
        self.assertLessEqual(board_w, viewport_w - 1)
        self.assertLessEqual(board_h, viewport_h - 1)


class OffsetBudget(unittest.TestCase):
    def should_keep_the_offset_budget_above_the_design_baseline(self):
        # given: sichtbare Bereiche ab Mindestfenstergröße und darüber
        heights = (480, 497, 700, 900, 1400)

        # then: das Budget reicht stets für die Ansprüche der
        # Startverteilung (DESIGN_OFFSET_BUDGET)
        for height in heights:
            with self.subTest(height=height):
                self.assertGreaterEqual(
                    offset_budget(height),
                    DESIGN_OFFSET_BUDGET - 1e-9,
                )

    def should_give_extra_height_to_the_offset_budget(self):
        # given: zwei sichtbare Bereiche mit gleicher Breite
        # when: der höhere Bereich verglichen wird
        # then: zusätzliche Höhe kommt den Säulen zugute (Brett oben bündig)
        self.assertGreater(
            offset_budget(900), offset_budget(600)
        )


class PileOffsets(unittest.TestCase):
    def should_keep_natural_offsets_for_starting_piles(self):
        # given: das Versatz-Budget der Startverteilung (6 verdeckt, 1 offen)
        # then: die natürlichen Abstände bleiben erhalten
        self.assertEqual(
            pile_offsets(6, 1, DESIGN_OFFSET_BUDGET),
            (FACE_DOWN_OFFSET, FACE_UP_OFFSET),
        )

    def should_keep_natural_offsets_with_two_open_cards(self):
        # given: 6 verdeckte und 2 offene Karten im Basis-Budget
        # (Grenzfall: die Spanne füllt das Budget exakt)
        # then: die natürlichen Abstände bleiben erhalten
        self.assertEqual(
            pile_offsets(6, 2, DESIGN_OFFSET_BUDGET),
            (FACE_DOWN_OFFSET, FACE_UP_OFFSET),
        )

    def should_squeeze_hidden_cards_first(self):
        # given: das Basis-Budget mit 6 verdeckten und 3 offenen Karten
        # when: die Versätze berechnet werden
        down, up = pile_offsets(6, 3, DESIGN_OFFSET_BUDGET)

        # then: die Rücken rücken enger, die offenen Karten bleiben natürlich
        self.assertLess(down, FACE_DOWN_OFFSET)
        self.assertEqual(up, FACE_UP_OFFSET)

    def should_squeeze_open_cards_after_the_hidden_floor(self):
        # given: das Basis-Budget mit 6 verdeckten und 6 offenen Karten
        # when: die Versätze berechnet werden
        down, up = pile_offsets(6, 6, DESIGN_OFFSET_BUDGET)

        # then: die Rücken sind am Minimum, die offenen Karten danach
        # gestaucht — aber enger auseinander als die Rücken
        self.assertEqual(down, FACE_DOWN_MIN)
        self.assertLess(up, FACE_UP_OFFSET)
        self.assertGreater(up, down)

    def should_squeeze_open_cards_without_hidden_cards(self):
        # given: eine Säule nur aus offenen Karten im Basis-Budget
        # when: die Versätze berechnet werden
        down, up = pile_offsets(0, 8, DESIGN_OFFSET_BUDGET)

        # then: nur die offenen Karten werden gestaucht (der Rücken-Versatz
        # ist ohne Rücken bedeutungslos)
        self.assertEqual(down, FACE_DOWN_OFFSET)
        self.assertLess(up, FACE_UP_OFFSET)

    def should_relax_offsets_with_a_larger_budget(self):
        # given: ein dreifach so großes Budget (hohes Fenster)
        # when: die Versätze einer 6+6-Säule berechnet werden
        down, up = pile_offsets(6, 6, 3 * DESIGN_OFFSET_BUDGET)

        # then: zusätzliche Höhe entspannt — keine Stauchung
        self.assertEqual(
            (down, up), (FACE_DOWN_OFFSET, FACE_UP_OFFSET)
        )

    def should_keep_every_pile_shape_within_budget(self):
        # given: alle Säulenformen, die Klondike hervorbringen kann
        # (höchstens 6 verdeckt, offene Folge Ass bis König)
        for face_down in range(7):
            for open_count in range(1, 20):
                with self.subTest(face_down=face_down, open=open_count):
                    # when: die Versätze im Basis-Budget berechnet werden
                    down, up = pile_offsets(
                        face_down, open_count, DESIGN_OFFSET_BUDGET
                    )
                    span = face_down * down + (open_count - 1) * up

                    # then: die Spanne bleibt im Budget, die offenen Karten
                    # liegen nie enger als die Rücken
                    self.assertLessEqual(span, DESIGN_OFFSET_BUDGET + 1e-9)
                    self.assertLessEqual(down, FACE_DOWN_OFFSET)
                    self.assertLessEqual(up, FACE_UP_OFFSET)
                    if face_down:
                        self.assertLessEqual(down, up)


if __name__ == "__main__":
    unittest.main()

