# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gleit-Animation: Karten wandern sanft an ihre neue Position.

Das Brett wird erst neu aufgebaut, wenn die Schwebekarten an ihrem
Ablageziel (oder zurück an der Quelle) angekommen sind; ein Press oder
ein Brett-Neuaufbau schließt das Gleiten sofort ab. Die Geschwindigkeit
liest die Einstellung `animate-moves` live.
"""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_condition,
    await_gsettings,
    card,
)
from solitude.drag import DROP_GLIDE_SPEED_PX_S  # noqa: E402
from solitude.main import MainWindow  # noqa: E402
from solitude.settings import KEY_ANIMATE_MOVES  # noqa: E402


class GlideOnRelease(UIDragTestCase):
    def setUp(self):
        super().setUp()
        self.win.drag.speed = 500  # moderat: Gleiten sichtbar, endet zügig

    def _drop_on_first_foundation(self, source):
        """Zieht die oberste Karte von `source` über den ersten Foundation-Slot."""
        dx, dy = self._drag_to_foundation(source)
        self.win.drag.release(dx, dy)

    def should_glide_dropped_cards_to_their_target(self):
        # given: ♠A auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        # when: das A auf die Foundation abgelegt wird
        self._drop_on_first_foundation(game.tableau[0])

        # then: das Modell ist sofort aktualisiert, das Brett zeigt das A
        # aber erst mit Ankunft des Gleitens
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNotNone(self.win.drag.glide, "Karten sollen gleiten")
        tableau_entries = [
            e for e in self.win.board.entries if e[3] is game.tableau[0]
        ]
        self.assertEqual(len(tableau_entries), 1)  # Quellsäule: leerer Slot
        self.assertIsNone(tableau_entries[0][0].card)
        self.assertFalse(
            any(e[0].card is not None
                for e in self.win.board.entries
                if e[3] is game.foundations[0]),
            "Das Brett zeigt das A erst, wenn das Gleiten angekommen ist",
        )

        # und nach dem Ankommen zeigt das Brett das A auf der Foundation
        self.assertTrue(await_condition(lambda: self.win.drag.glide is None))
        foundation = [
            e for e in self.win.board.entries if e[3] is game.foundations[0]
        ][-1]
        self.assertEqual(foundation[0].card.rank, "A")

    def should_glide_invalid_drops_back_to_the_source(self):
        # given: ♠8 auf Säule 1
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))
        self._rebuild()

        # when: die Karte ins Leere gezogen und losgelassen wird
        self._drag(tableau[0], 200, 300)  # ins Leere → zurück zur Quelle

        # then: das Modell ist sofort zurück, das Brett zeigt die Karte
        # erst mit Ankunft des Rück-Gleitens
        self.assertIs(tableau[0].top().rank, "8")  # Modell sofort
        self.assertIsNotNone(self.win.drag.glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is tableau[0]][0][0].card,
            "Brett zeigt noch den Stand ohne die gezogene Karte",
        )
        self.assertTrue(await_condition(lambda: self.win.drag.glide is None))
        self.assertEqual(
            [e for e in self.win.board.entries if e[3] is tableau[0]][0][0].card.rank,
            "8",
            "Karte muss nach dem Gleiten im Brett sichtbar sein",
        )

    def should_glide_double_click_moves_to_the_foundation(self):
        # given: ♠A auf Säule 1
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        # when: das A per Doppelklick auf die Foundation befördert wird
        self._double_click(game.tableau[0])

        # then: die Quelle ist sofort geleert, das Ziel zeigt das A erst
        # mit der Ankunft — sonst stünde die Karte doppelt da
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNotNone(self.win.drag.glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
        )
        self.assertFalse(
            any(e[0].card is not None
                for e in self.win.board.entries
                if e[3] is game.foundations[0]),
            "Das Brett zeigt das A erst, wenn das Gleiten angekommen ist",
        )
        self.assertTrue(await_condition(lambda: self.win.drag.glide is None))
        self.assertTrue(game.tableau[0].is_empty())
        foundation = [
            e for e in self.win.board.entries if e[3] is game.foundations[0]
        ][-1]
        self.assertEqual(foundation[0].card.rank, "A")

    def should_finish_the_glide_on_the_next_press(self):
        # given: ein laufendes Gleiten nach einem Drop
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()
        px, py = self._center(self._top_entry(game.tableau[0]))
        self._drop_on_first_foundation(game.tableau[0])
        assert self.win.drag.glide is not None

        # when: sofort der nächste Press erfolgt
        self.win.drag.press(px, py)
        self.win.drag.release(0.0, 0.0)

        # then: das Gleiten ist abrupt abgeschlossen, das Brett konsistent
        self.assertIsNone(self.win.drag.glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
            "Brett muss nach dem Abbruch konsistent neu aufgebaut sein",
        )

    def should_discard_the_glide_on_board_rebuild(self):
        # given: ein laufendes Gleiten nach einem Drop
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()
        self._drop_on_first_foundation(game.tableau[0])
        assert self.win.drag.glide is not None

        # when: das Brett neu aufgebaut wird (z. B. „Neues Spiel")
        self.win.refresh_ui()

        # then: das laufende Gleiten ist verworfen
        self.assertIsNone(self.win.drag.glide)
        self.assertIsNone(
            [e for e in self.win.board.entries if e[3] is game.tableau[0]][0][0].card,
        )


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class AnimateMovesSetting(UIDragTestCase):
    def should_follow_the_animate_moves_setting(self):
        # given: ein frisches Fenster ohne Test-Override
        settings_obj = self.win._prefs.settings
        original = settings_obj.get_boolean(KEY_ANIMATE_MOVES)
        window = MainWindow(self.app)  # frisches Fenster ohne Test-Override

        try:
            # when: die Einstellung aus und wieder an geschaltet wird
            settings_obj.set_boolean(KEY_ANIMATE_MOVES, False)
            settings_followed_off = await_gsettings(
                lambda: window.drag.speed == 0
            )
            settings_obj.set_boolean(KEY_ANIMATE_MOVES, True)
            settings_followed_on = await_gsettings(
                lambda: window.drag.speed == DROP_GLIDE_SPEED_PX_S
            )

            # then: die Gleit-Geschwindigkeit folgt der Einstellung live
            self.assertTrue(settings_followed_off)
            self.assertTrue(settings_followed_on)
        finally:
            window.destroy()
            settings_obj.set_boolean(KEY_ANIMATE_MOVES, original)  # zurücksetzen


if __name__ == "__main__":
    unittest.main()

