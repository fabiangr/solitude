"""Ungültige, abgebrochene oder verweigerte Drags ändern nichts.

Ein unzulässiger Drag legt die Karte an der Quelle zurück, ein Abbruch
ebenso; die darunterliegende Quelle bleibt verdeckt. Verdeckte Karten
sind nicht greifbar, und die Quell-Säule wird erst nach erfolgreichem
Ablegen aufgedeckt.
"""
import unittest

from helpers import card, fresh_game
from ui_support import UIDragTestCase


class TestInvalidDragRestoresSource(UIDragTestCase):
    def test_invalid_move_returns_card(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))  # illegales Ziel: leere Säule
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        self.assertIs(tableau[0].top().rank, "8")

    def test_source_stays_hidden_after_invalid_move(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        self.assertIs(tableau[0].top().rank, "3")
        # die darunter liegende Karte bleibt verdeckt
        self.assertFalse(list(tableau[0])[0].face_up, "Rückkehr ohne Aufdeckung")

    def test_cancel_keeps_source_hidden(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.win._on_drag_cancel(None, None)
        self._pump(80)

        self.assertIs(tableau[0].top().rank, "3")
        # die darunter liegende Karte bleibt verdeckt
        self.assertFalse(list(tableau[0])[0].face_up, "Abbruch ohne Aufdeckung")

    def test_face_down_card_not_draggable(self):
        game = self.win.game
        tableau = game.tableau[2]
        tableau.extend([card("♣", "5", face_up=False), card("♥", "4")])
        self._rebuild()

        entry = [e for e in self.win.board.entries if e[3] is tableau][0]
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 50, 50)
        self.win._on_drag_end(None, 50, 50)

        self.assertIsNone(self.win._drag)
        self.assertEqual(len(tableau), 2)


class TestSourceRevealedOnlyAfterDrop(UIDragTestCase):
    def test_source_hidden_until_successful_drop(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        tableau[1].add(card("♠", "4"))
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        # Quelle zeigt die darunter liegende Karte, aber noch VERDECKT
        self.assertFalse(
            tableau[0].top().face_up, "Aufdeckung erst beim erfolgreichen Ablegen"
        )
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(tableau[1].top().rank, "3")
        self.assertTrue(
            tableau[0].top().face_up, "nach erfolgreichem Ablegen aufgedeckt"
        )


class TestRestoreCardsApi(unittest.TestCase):
    def test_restore_cards_returns_to_source(self):
        game = fresh_game()
        pile = game.tableau[1]
        pile.extend([card("♠", "9", face_up=False)])
        seq = [card("♥", "8"), card("♠", "7")]

        game.restore_cards(pile, seq)

        self.assertEqual(len(pile), 3)
        self.assertIs(pile.top(), seq[-1])


if __name__ == "__main__":
    unittest.main()
