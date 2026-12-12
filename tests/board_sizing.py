# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Brett-Anzeige bei Fensteränderungen: feste Kartengröße, kein Überlauf.

Die Karten behalten mit CARD_SCALE immer dieselbe Größe, das Brett sitzt
oben bündig und wird horizontal zentriert — es bleibt stets vollständig
im sichtbaren Bereich, und die Spielfläche zeichnet niemals Scrollbalken
(EXTERNAL-Richtlinie). Lange Säulen stauchen ihre Versätze im Budget des
sichtbaren Bereichs.
"""

from gi.repository import Gtk  # noqa: E402  (ui_support lädt die Bindings)

from ui_support import (  # noqa: E402
    UIDragTestCase,
    await_condition,
    card,
)
from solitude.game import Game  # noqa: E402
from solitude.board_layout import (  # noqa: E402
    CARD_HEIGHT,
    CARD_SCALE,
    CARD_WIDTH,
    BOARD_DESIGN_WIDTH,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    board_origin,
    offset_budget,
    pile_offsets,
)


class ConstantCardSize(UIDragTestCase):
    def _card_size(self):
        """Angezeigte Pixelgröße des ersten Karten-Widgets."""
        widget = self.win.board.entries[0][0]
        return widget.get_width(), widget.get_height()

    def should_keep_card_size_constant_on_window_resize(self):
        # given: ein Fenster in Mindestgröße mit seinen Karten
        before_scale = self.win.board.scale
        before_origin = self.win.board.origin
        before_size = self._card_size()

        # when: das Fenster vergrößert und wieder auf die Mindestgröße
        # gebracht wird (Fenster-/Surface-Größe kommen über die Frame-Clock —
        # pollend warten statt feste Pump-Zeiten, unter Last sonst flaky)
        self.win.set_default_size(1400, 900)
        if not await_condition(lambda: self.win.board.origin != before_origin):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")
        big_origin = self.win.board.origin
        self.win.set_default_size(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.assertTrue(
            await_condition(lambda: self.win.board.origin != big_origin),
            "Nach dem Verkleinern muss sich das Brett wieder neu zentrieren",
        )

        # then: Maßstab und Kartengröße bleiben — nur der Ursprung wandert
        self.assertAlmostEqual(self.win.board.scale, before_scale)
        self.assertAlmostEqual(self.win.board.scale, CARD_SCALE)
        self.assertEqual(self._card_size(), before_size)
        self.assertEqual(
            self._card_size(),
            (
                round(CARD_WIDTH * CARD_SCALE),
                round(CARD_HEIGHT * CARD_SCALE),
            ),
        )
        self._assert_board_in_viewport()

    def should_center_the_board_horizontally_and_align_it_top(self):
        # given: das sichtbare Spielfeld im aktuellen Fenster
        vp = self.win.game_area.get_child()
        scale = self.win.board.scale

        # then: der Ursprung ist horizontal zentriert, oben bündig
        self.assertEqual(
            self.win.board.origin,
            board_origin(vp.get_width()),
        )
        origin_x, origin_y = self.win.board.origin
        self.assertAlmostEqual(
            origin_x * 2 + round(BOARD_DESIGN_WIDTH * scale),
            vp.get_width(),
            delta=2,
        )
        self.assertEqual(origin_y, 0)


class LongPiles(UIDragTestCase):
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

    def should_fit_the_classic_layout_into_the_visible_area(self):
        # given: die klassische Startverteilung
        self.win.game.new_game()
        self.win.refresh_ui()
        self._pump(80)

        # then: alle Karten liegen im sichtbaren Bereich
        self._assert_board_in_viewport()

    def should_fit_grown_piles_into_the_visible_area(self):
        # given: eine 19 Karten lange Säule (6 verdeckt, 13 offen)
        self._build_long_pile(face_down=6, open_count=13)

        # then: auch sie bleibt im sichtbaren Bereich
        self._assert_board_in_viewport()

    def should_squeeze_hidden_cards_harder_than_open_cards(self):
        # given: eine 19 Karten lange Säule
        pile = self._build_long_pile(face_down=6, open_count=13)
        entries = self._pile_entries(pile)
        self.assertEqual(len(entries), 19)

        # when: die Abstände je Karten-Sichtbarkeit gemessen werden
        back_gaps = []
        open_gaps = []
        for above, below in zip(entries, entries[1:]):
            gap = below[2] - above[2]
            (open_gaps if above[0].card.face_up else back_gaps).append(gap)

        # then: verdeckte Karten liegen enger als offene
        self.assertTrue(back_gaps)
        self.assertTrue(open_gaps)
        self.assertLess(max(back_gaps), min(open_gaps))

    def should_relax_squeezed_piles_when_the_window_grows(self):
        # given: eine gestauchte 6+13-Säule im Mindestfenster
        pile = self._build_long_pile(face_down=6, open_count=13)
        vp = self.win.game_area.get_child()
        before = self._open_gap(pile)

        # when: das Fenster bei gleicher Breite höher gemacht wird
        # (pollend warten — Frame-Clock, unter Last sonst flaky)
        self.win.set_default_size(800, 1000)
        if not await_condition(lambda: self._open_gap(pile) > before):
            self.skipTest("Fenstergröße nicht programmierbar änderbar")

        # then: der Versatz entspricht exakt dem Budget des sichtbaren
        # Bereichs unterhalb des Bretts
        budget = offset_budget(
            vp.get_height() - self.win.board.origin[1]
        )
        self.assertAlmostEqual(
            self._open_gap(pile), pile_offsets(6, 13, budget)[1], places=9,
        )
        self._assert_board_in_viewport()

    def should_keep_the_card_scale_constant_for_long_piles(self):
        # given: der Brett-Maßstab vor dem Aufbau einer langen Säule
        before = self.win.board.scale

        # when: eine 19 Karten lange Säule aufgebaut wird
        self._build_long_pile(face_down=6, open_count=13)

        # then: weder Säulenlänge noch Fenstergröße bestimmen die Kartengröße
        self.assertAlmostEqual(self.win.board.scale, before)
        self.assertAlmostEqual(self.win.board.scale, CARD_SCALE)

    def should_never_show_scrollbars(self):
        # given: das Spielfeld als ScrolledWindow mit EXTERNAL-Richtlinie
        # then: es zeichnet niemals Scrollbalken
        h_policy, v_policy = self.win.game_area.get_policy()
        self.assertEqual(h_policy, Gtk.PolicyType.EXTERNAL)
        self.assertEqual(v_policy, Gtk.PolicyType.EXTERNAL)

