# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Ablage per optischer Überlappung der Schwebekarten.

Maßgeblich ist die überdeckte Fläche, nicht die Cursor-Position: Von
mehreren überlappten Stapeln gewinnt der größte regelkonforme; Stock
und Waste ziehen nie (dorthin wird nicht abgelegt), bei Folgen zählt
die ganze Schwebekarten-Folge.
"""

from ui_support import (
    CARD_WIDTH,
    COLUMN_PITCH,
    TABLEAU_TOP,
    UIDragTestCase,
    card,
)


class OverlapDrop(UIDragTestCase):
    def should_drop_on_overlap_without_cursor_on_target(self):
        # given: ♠A auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        # when: die Schwebekarte so bewegt wird, dass sie in den
        # Foundation-Slot ragt, der Cursor aber zwischen den Reihen bleibt
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.assertIsNone(
            self.win.board.entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: die Überlappung entscheidet — das A landet auf der Foundation
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[0].is_empty())

    def should_prefer_the_matching_pile_on_overlap(self):
        # given: ♠A auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        # when: der Cursor über dem unpassenden Slot (Säule 4) liegt,
        # die Schwebekarte aber die Foundation überlappt
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (80 - TABLEAU_TOP) * self.win.board.scale
        hit = self.win.board.entry_at(px + dx, py + dy)
        assert hit is not None
        self.assertIs(
            hit[3], game.tableau[3],
            "Vorbedingung: Cursor liegt auf dem unpassenden Slot",
        )
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: unter den regelkonformen Zielen gewinnt die Foundation
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[3].is_empty())

    def should_restore_when_only_non_targets_overlap(self):
        # given: ♠8 auf Säule 1, ♦5 im Waste
        game = self.win.game
        game.waste.add(card("♦", "5"))
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()

        # when: ♠8 in den Waste geschoben wird (dorthin wird nie abgelegt)
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = COLUMN_PITCH * self.win.board.scale
        dy = (40 - TABLEAU_TOP) * self.win.board.scale
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: die Karte kehrt zurück, der Waste bleibt unverändert
        self.assertIsNone(self.win.drag.state)
        self.assertIs(game.tableau[0].top().rank, "8")
        self.assertIs(game.waste.top().rank, "5")

    def should_count_the_whole_sequence_for_overlap(self):
        # given: ♠8/♥7 auf Säule 1, ♥9 auf Säule 3
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♠", "8"), card("♥", "7")])
        tableau[2].add(card("♥", "9"))
        self._rebuild()

        # when: ♠8 an der freiliegenden Oberkante gegriffen und die Folge
        # so angehoben wird, dass nur ♥7 das Ziel überlappt
        entry = [e for e in self.win.board.entries if e[3] is tableau[0]][0]
        _w, x, y, _p = entry
        px, py = self.win.board.pixel_position(x + CARD_WIDTH / 2, y + 6)
        dx = 2 * COLUMN_PITCH * self.win.board.scale
        dy = -TABLEAU_TOP * self.win.board.scale
        self.assertIsNone(
            self.win.board.entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )
        self.win.drag.press(px, py)
        assert self.win.drag.state is not None
        self.assertEqual(len(self.win.drag.state.cards), 2)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: die ganze Folge zählt und landet gemeinsam auf dem Ziel
        self.assertEqual(len(tableau[2]), 3)
        self.assertIs(tableau[2].top().rank, "7")
        self.assertTrue(tableau[0].is_empty())


class DropTargetHighlight(UIDragTestCase):
    def _highlighted(self):
        return [entry[3] for entry in self.win.board.entries if entry[0].highlight]

    def should_highlight_the_valid_drop_target_while_dragging(self):
        # given: ♠A auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        # when: die Karte Richtung Foundation gezogen wird
        self._drag_to_foundation(game.tableau[0])

        # then: genau die Foundation trägt den Akzentring
        self.assertEqual(self._highlighted(), [game.foundations[0]])

    def should_highlight_nothing_over_empty_space(self):
        # given: ♠8 auf Säule 1 (passt auf keine leere Säule)
        game = self.win.game
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()
        px, py = self._center(self._top_entry(game.tableau[0]))

        # when: die Karte über leeren Raum bewegt wird
        self.win.drag.press(px, py)
        self.win.drag.move(200, 300)

        # then: kein Stapel ist markiert
        self.assertEqual(self._highlighted(), [])

    def should_end_the_highlight_with_the_move(self):
        # given: ein laufender Drag mit markierter Foundation
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        dx, dy = self._drag_to_foundation(game.tableau[0])

        # when: der Drag endet
        self.win.drag.release(dx, dy)

        # then: die Markierung verschwindet
        self.assertEqual(self._highlighted(), [])

