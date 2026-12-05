"""UI: Beim Loslassen gleiten die Karten sanft an ihre neue Position.

Das Brett wird erst neu aufgebaut, wenn die Schwebekarten an ihrem
Ablageziel (oder zurück an der Quelle) angekommen sind; ein Press oder
ein Brett-Neuaufbau schließt das Gleiten sofort ab.
"""
import unittest

from ui_support import (  # noqa: E402
    COLUMN_PITCH,
    TABLEAU_TOP,
    UIDragTestCase,
    await_condition,
    card,
)


class TestGlideOnRelease(UIDragTestCase):
    def setUp(self):
        super().setUp()
        self.win._glide_speed = 500  # moderat: Gleiten sichtbar, endet zügig

    def test_dropped_card_glides_to_target(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        # Modell sofort aktualisiert, Brett zeigt aber noch den Stand vor dem Drop
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNotNone(self.win._glide, "Karten sollen gleiten")
        tableau_entries = [e for e in self.win.board.entries if e[3] is game.tableau[0]]
        self.assertEqual(len(tableau_entries), 1)  # Quellsäule: leerer Slot
        self.assertIsNone(tableau_entries[0][0].card)
        self.assertFalse(
            any(e[0].card is not None
                for e in self.win.board.entries if e[3] is game.foundations[0]),
            "Das Brett zeigt das A erst, wenn das Gleiten angekommen ist",
        )

        self.assertTrue(await_condition(lambda: self.win._glide is None))
        tableau_entries = [e for e in self.win.board.entries if e[3] is game.tableau[0]]
        self.assertEqual(len(tableau_entries), 1)  # jetzt: leerer Slot
        self.assertIsNone(tableau_entries[0][0].card)
        foundation = [
            e for e in self.win.board.entries if e[3] is game.foundations[0]
        ][-1]
        self.assertEqual(foundation[0].card.rank, "A")

    def test_invalid_drop_glides_back_to_source(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück zur Quelle

        self.assertIs(tableau[0].top().rank, "8")  # Modell sofort
        self.assertIsNotNone(self.win._glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is tableau[0]][0][0].card,
            "Brett zeigt noch den Stand ohne die gezogene Karte",
        )

        self.assertTrue(await_condition(lambda: self.win._glide is None))
        self.assertEqual(
            [e for e in self.win.board.entries if e[3] is tableau[0]][0][0].card.rank,
            "8",
            "Karte muss nach dem Gleiten im Brett sichtbar sein",
        )

    def test_double_click_moves_glide_to_foundation(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        self._double_click(game.tableau[0])

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNotNone(self.win._glide)
        # Quelle geleert; das Ziel zeigt das A erst mit der Ankunft —
        # sonst stünde die Karte doppelt: schwebend und bereits abgelegt
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
        )
        self.assertFalse(
            any(e[0].card is not None
                for e in self.win.board.entries if e[3] is game.foundations[0]),
            "Das Brett zeigt das A erst, wenn das Gleiten angekommen ist",
        )

        self.assertTrue(await_condition(lambda: self.win._glide is None))
        self.assertTrue(game.tableau[0].is_empty())
        foundation = [
            e for e in self.win.board.entries if e[3] is game.foundations[0]
        ][-1]
        self.assertEqual(foundation[0].card.rank, "A")

    def test_press_while_gliding_finishes_glide(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)
        assert self.win._glide is not None

        # sofortiger nächster Press schließt das Gleiten abrupt ab
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIsNone(self.win._glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
            "Brett muss nach dem Abbruch konsistent neu aufgebaut sein",
        )

    def test_refresh_during_glide_discards_it(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()
        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win.board.scale
        dy = (60 - TABLEAU_TOP) * self.win.board.scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)
        assert self.win._glide is not None

        # z. B. „Neues Spiel“: Brett-Neuaufbau verwirft das laufende Gleiten
        self.win.refresh_ui()

        self.assertIsNone(self.win._glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
        )


if __name__ == "__main__":
    unittest.main()
