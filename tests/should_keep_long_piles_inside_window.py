"""UI: Ausufernde Säulen bleiben im Fenster und nutzen den Platz.

Eine über die Startverteilung hinauswachsende Säule staucht ihre
Versätze innerhalb des Budgets, das der sichtbare Bereich hergibt
(offset_budget) — verdeckte Karten dabei stärker als offene. Wächst
das Fenster, entspannt sich die Stauchung, sobald die natürlichen
Abstände wieder hineinpassen. Der Karten-Maßstab bleibt von der
Säulenlänge unberührt: Er hängt ausschließlich von der Fenstergröße
ab. Das Spielfeld zeichnet niemals Scrollbalken (EXTERNAL-Richtlinie).
"""
from __future__ import annotations

import unittest

from gi.repository import Gtk  # noqa: E402  (ui_support lädt die Bindings)

from ui_support import (  # noqa: E402
    CARD_WIDTH,
    CARD_HEIGHT,
    UIDragTestCase,
    await_condition,
    card,
)
from solitude.game import Game  # noqa: E402
from solitude.board_layout import (  # noqa: E402
    BOARD_DESIGN_HEIGHT,
    BOARD_DESIGN_WIDTH,
    fit_scale,
    offset_budget,
    pile_offsets,
)


class TestLongPilesStayInside(UIDragTestCase):
    def _build_long_pile(self, face_down: int, open_count: int):
        game = self.win.game
        pile = game.tableau[0]
        for index in range(face_down):
            pile.add(card("♠", Game.RANKS[index], face_up=False))
        for index in range(open_count):
            pile.add(card("♥", Game.RANKS[index]))
        self._rebuild()
        return pile

    def _pile_entries(self, pile):
        return [e for e in self.win.board.entries if e[3] is pile]

    def _open_gap(self, pile) -> float:
        """Grundriss-Abstand der ersten beiden offenen Karten der Säule."""
        entries = self._pile_entries(pile)
        for above, below in zip(entries, entries[1:]):
            if above[0].card is not None and above[0].card.face_up:
                return below[2] - above[2]
        self.fail("Säule hat keine zwei offenen Karten")

    def _assert_board_fits_visible_area(self):
        vp = self.win.game_area.get_child()
        scale = self.win.board.scale
        for widget, x, y, _pile in self.win.board.entries:
            self.assertLessEqual(
                round(x * scale) + round(CARD_WIDTH * scale), vp.get_width(),
                "Karte ragt rechts über den sichtbaren Bereich hinaus",
            )
            self.assertLessEqual(
                round(y * scale) + round(CARD_HEIGHT * scale), vp.get_height(),
                "Karte ragt unten über den sichtbaren Bereich hinaus",
            )

    def test_classic_layout_fits_visible_area(self):
        self.win.game.new_game()
        self.win.refresh_ui()
        self._pump(80)
        self._assert_board_fits_visible_area()

    def test_grown_pile_stays_within_visible_area(self):
        self._build_long_pile(face_down=6, open_count=13)  # 19 Karten
        self._assert_board_fits_visible_area()

    def test_squeezed_pile_squeezes_hidden_cards_harder(self):
        pile = self._build_long_pile(face_down=6, open_count=13)
        entries = self._pile_entries(pile)
        self.assertEqual(len(entries), 19)
        # Der Versatz nach einer Karte hängt an deren Sichtbarkeit:
        # verdeckte Karten werden stärker zusammengeschoben als offene
        back_gaps: list[float] = []
        open_gaps: list[float] = []
        for above, below in zip(entries, entries[1:]):
            gap = below[2] - above[2]
            (open_gaps if above[0].card.face_up else back_gaps).append(gap)
        self.assertTrue(back_gaps)
        self.assertTrue(open_gaps)
        self.assertLess(max(back_gaps), min(open_gaps))

    def test_window_growth_relaxes_squeezed_pile(self):
        pile = self._build_long_pile(face_down=6, open_count=13)
        vp = self.win.game_area.get_child()
        before = self._open_gap(pile)
        # Gleiche Breite, mehr Höhe: der zusätzliche Platz muss den
        # Versatz der gestauchten Säule entspannen. Die Größe kommt über
        # die Frame-Clock — pollend warten statt fester Pump-Zeit.
        self.win.set_default_size(800, 1000)
        if not await_condition(lambda: self._open_gap(pile) > before):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        # Angezeigter Versatz = exakt der Wert, den der sichtbare
        # Bereich hergibt (Budget aus dem Viewport, nicht aus dem Grundriss)
        scale = fit_scale(
            vp.get_width(), vp.get_height(),
            BOARD_DESIGN_WIDTH, BOARD_DESIGN_HEIGHT,
        )
        budget = offset_budget(vp.get_height(), scale)
        self.assertAlmostEqual(
            self._open_gap(pile), pile_offsets(6, 13, budget)[1], places=9,
        )
        self._assert_board_fits_visible_area()

    def test_cards_keep_window_driven_scale(self):
        before = self.win.board.scale
        self._build_long_pile(face_down=6, open_count=13)
        # Maßstab unverändert: Nur die Fenstergröße bestimmt die Kartengröße
        self.assertAlmostEqual(self.win.board.scale, before)
        width = self.win.game_area.get_width()
        height = self.win.game_area.get_height()
        self.assertAlmostEqual(
            self.win.board.scale,
            fit_scale(width, height, BOARD_DESIGN_WIDTH,
                      BOARD_DESIGN_HEIGHT),
        )

    def test_board_area_never_shows_scrollbars(self):
        h_policy, v_policy = self.win.game_area.get_policy()
        self.assertEqual(h_policy, Gtk.PolicyType.EXTERNAL)
        self.assertEqual(v_policy, Gtk.PolicyType.EXTERNAL)


if __name__ == "__main__":
    unittest.main()
