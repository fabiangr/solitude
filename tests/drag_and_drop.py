# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Drag & Drop: Ziehen, Ablegen, Zurücklegen.

Ein Press auf einer offenen Karte nimmt die regelkonforme Folge vom
Stapel und lässt sie als Schwebekarte folgen; am Ende zählt die
Überlappung mit dem Ziel. Unzulässige oder abgebrochene Drags legen
die Karten unverändert zurück, ohne die Quelle aufzudecken; die
Schwebekarten bleiben dabei im sichtbaren Bereich.
"""
import unittest

from helpers import fresh_game
from ui_support import CARD_WIDTH, CARD_HEIGHT, UIDragTestCase, card


class ValidMoves(UIDragTestCase):
    def should_move_a_card_to_a_tableau_pile_on_valid_drop(self):
        # given: ♠8 auf Säule 1, ♥9 auf Säule 2
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))
        tableau[1].add(card("♥", "9"))
        self._rebuild()

        # when: ♠8 auf Säule 2 gezogen und dort abgelegt wird
        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py
        self.win.drag.press(px, py)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: die Karte hängt regelkonform auf der Zielsäule
        self.assertIs(tableau[1].top().rank, "8")
        self.assertTrue(tableau[1].top().face_up)
        self.assertTrue(tableau[0].is_empty())

    def should_drag_whole_open_sequences_and_flip_the_source(self):
        # given: eine Säule mit verdeckter ♣5 und der Folge ♠8, ♥7, ♣6
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend(
            [
                card("♣", "5", face_up=False),
                card("♠", "8"),
                card("♥", "7"),
                card("♣", "6"),
            ]
        )
        tableau[1].add(card("♥", "9"))
        self._rebuild()

        # when: die Folge ab ♠8 gegriffen und auf ♥9 abgelegt wird
        entry = [e for e in self.win.board.entries if e[3] is tableau[0]][1]
        px, py = self.win.board.pixel_position(
            entry[1] + CARD_WIDTH / 2, entry[2] + 6
        )
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py
        self.win.drag.press(px, py)
        assert self.win.drag.state is not None
        self.assertEqual(len(self.win.drag.state.cards), 3)
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: alle drei Karten wechseln gemeinsam, die Quelle deckt auf
        self.assertEqual(len(tableau[1]), 4)
        self.assertIs(tableau[1].top().rank, "6")
        self.assertIs(tableau[0].top().rank, "5")
        self.assertTrue(tableau[0].top().face_up, "Quelle muss aufdecken")


class RestoreRules(UIDragTestCase):
    def should_return_cards_after_an_invalid_drag(self):
        # given: ♠8 auf Säule 1, kein passendes Ziel in Reichweite
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))  # illegales Ziel: leere Säule
        self._rebuild()

        # when: die Karte ins Leere gezogen und dort losgelassen wird
        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        # then: sie kehrt an die Quelle zurück
        self.assertIs(tableau[0].top().rank, "8")

    def should_keep_the_source_hidden_after_an_invalid_drag(self):
        # given: eine Säule mit verdeckter ♣5 unter offener ♥3
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        # when: ♥3 ins Leere gezogen und zurückgelegt wird
        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        # then: die Rückkehr deckt die Quelle nicht auf
        self.assertIs(tableau[0].top().rank, "3")
        self.assertFalse(list(tableau[0])[0].face_up, "Rückkehr ohne Aufdeckung")

    def should_keep_the_source_hidden_on_drag_cancel(self):
        # given: ein laufender Drag von ♥3 (darunter verdeckte ♣5)
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        assert self.win.drag.state is not None

        # when: der Drag vom System abgebrochen wird
        self.win.drag.cancel()
        self._pump(80)

        # then: die Karte ist zurück, die Quelle bleibt verdeckt
        self.assertIs(tableau[0].top().rank, "3")
        self.assertFalse(list(tableau[0])[0].face_up, "Abbruch ohne Aufdeckung")

    def should_not_drag_face_down_cards(self):
        # given: eine Säule mit verdeckter ♣5 unter offener ♥4
        game = self.win.game
        tableau = game.tableau[2]
        tableau.extend([card("♣", "5", face_up=False), card("♥", "4")])
        self._rebuild()

        # when: die verdeckte Karte gegriffen, bewegt und losgelassen wird
        entry = [e for e in self.win.board.entries if e[3] is tableau][0]
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        self.win.drag.move(50, 50)
        self.win.drag.release(50, 50)

        # then: es startet kein Drag, die Karten bleiben liegen
        self.assertIsNone(self.win.drag.state)
        self.assertEqual(len(tableau), 2)

    def should_reveal_the_source_only_after_a_successful_drop(self):
        # given: ♥3 auf verdeckter ♣5, Ziel ♥4 auf Säule 2
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        tableau[1].add(card("♠", "4"))
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        # when: der Drag beginnt und zum Ziel bewegt wird
        self.win.drag.press(px, py)
        assert self.win.drag.state is not None
        self.assertFalse(
            tableau[0].top().face_up, "Aufdeckung erst beim erfolgreichen Ablegen"
        )
        self.win.drag.move(dx, dy)
        self.win.drag.release(dx, dy)

        # then: erst nach dem erfolgreichen Ablegen ist die Quelle sichtbar
        self.assertIs(tableau[1].top().rank, "3")
        self.assertTrue(
            tableau[0].top().face_up, "nach erfolgreichem Ablegen aufgedeckt"
        )


class RestoreCardsApi(unittest.TestCase):
    def should_restore_cards_to_the_source_pile(self):
        # given: eine Säule mit verdeckter ♠9 und eine entfernte Folge
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend([card("♠", "9", face_up=False)])
        sequence = [card("♥", "8"), card("♠", "7")]

        # when: die Folge per restore_cards zurückgelegt wird
        game.restore_cards(pile, sequence)

        # then: sie liegt unverändert oben auf
        self.assertEqual(len(pile), 3)
        self.assertIs(pile.top(), sequence[-1])


class GhostClamping(UIDragTestCase):
    def should_clamp_drag_ghosts_to_the_viewport(self):
        # given: ♠A auf Säule 1 und ein Drag weit über den Rand hinaus
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win.drag.press(px, py)
        self.win.drag.move(5000.0, 5000.0)

        # then: die Schwebekarte bleibt vollständig im sichtbaren Bereich
        drag = self.win.drag.state
        assert drag is not None
        vp = self.win.game_area.get_child()
        card_w = round(CARD_WIDTH * self.win.board.scale)
        card_h = round(CARD_HEIGHT * self.win.board.scale)
        self.assertGreaterEqual(drag.last_px, 0)
        self.assertGreaterEqual(drag.last_py, 0)
        self.assertLessEqual(drag.last_px, vp.get_width() - card_w)
        self.assertLessEqual(drag.last_py, vp.get_height() - card_h)

        # und das Loslassen im angeknallten Zustand legt regelkonform zurück
        self.win.drag.release(5000.0, 5000.0)
        self._pump(100)
        self.assertIs(game.tableau[0].top().rank, "A")

    def should_count_the_tail_into_the_ghost_clamp(self):
        # given: eine dreikartige Folge ♠A, ♥2, ♠3 auf Säule 2
        game = self.win.game
        pile = game.tableau[1]
        pile.add(card("♠", "3"))
        pile.add(card("♥", "2"))
        pile.add(card("♠", "A"))
        self._rebuild()

        # when: die unterste Karte am unverdeckten Streifen gegriffen und
        # weit nach unten gezogen wird
        entry = [e for e in self.win.board.entries if e[3] is pile][0]
        _w, x, y, _p = entry
        px, py = self.win.board.pixel_position(x + CARD_WIDTH / 2, y + 2)
        self.win.drag.press(px, py)
        self.win.drag.move(5000.0, 5000.0)

        # then: die Folgekarten zählen in die Klemmung — nichts ragt unten raus
        drag = self.win.drag.state
        assert drag is not None
        self.assertEqual(len(drag.cards), 3)
        vp = self.win.game_area.get_child()
        card_h = round(CARD_HEIGHT * self.win.board.scale)
        tail = round(
            (len(drag.cards) - 1) * drag.tail_offset * self.win.board.scale
        )
        self.assertLessEqual(
            drag.last_py,
            vp.get_height() - card_h - tail,
            "Schwebekarten-Folge ragt unten über den sichtbaren Bereich",
        )

        # Loslassen weit außerhalb: Folge kehrt zur Quelle zurück
        self.win.drag.release(5000.0, 5000.0)
        self._pump(100)
        self.assertIs(pile.top().rank, "A")




if __name__ == "__main__":
    unittest.main()
