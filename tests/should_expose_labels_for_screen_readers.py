"""UI: Karten und Plätze tragen deutsche Beschriftungen für Screenreader.

Die Beschriftung nennt Karte und Lage („Herz Ass, Reihe 3“) bzw. den leeren
Platz („Leerer Platz, Zielstapel 2“). Verdeckte Karten nennen nur ihre Lage —
ihr Wert bleibt verborgen, wie es das Spiel verlangt.
"""
import unittest

from ui_support import UIDragTestCase, card


class TestEntryLabels(UIDragTestCase):
    def _label(self, pile):
        return self._top_entry(pile)[0].label

    def test_open_card_names_suit_rank_and_place(self):
        game = self.win.game
        game.tableau[2].add(card("♥", "A"))
        self._rebuild()

        self.assertEqual(self._label(game.tableau[2]), "Herz Ass, Reihe 3")

    def test_face_down_card_does_not_reveal_its_value(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "7", face_up=False))
        self._rebuild()

        self.assertEqual(self._label(game.tableau[0]), "Verdeckte Karte, Reihe 1")

    def test_empty_slot_names_its_pile(self):
        game = self.win.game
        self._rebuild()

        self.assertEqual(self._label(game.foundations[1]), "Leerer Platz, Zielstapel 2")
        self.assertEqual(self._label(game.tableau[6]), "Leerer Platz, Reihe 7")

    def test_stock_and_waste_are_named(self):
        game = self.win.game
        game.stock.add(card("♦", "10", face_up=False))
        game.waste.add(card("♦", "10"))
        self._rebuild()

        self.assertEqual(self._label(game.stock), "Verdeckte Karte, Nachziehstapel")
        self.assertEqual(self._label(game.waste), "Karo Zehn, Ablagestapel")

    def test_labels_follow_the_game_state(self):
        """Nach einem Zug trägt der Eintrag die neue Karte an der neuen Lage."""
        game = self.win.game
        game.tableau[0].add(card("♣", "K"))
        self._rebuild()
        self.assertEqual(self._label(game.tableau[0]), "Kreuz König, Reihe 1")

        self._drag_to(game.tableau[0], game.tableau[1])
        self.assertIn("Reihe 2", self._label(game.tableau[1]))

    def _drag_to(self, source, target):
        """Zieht die oberste Karte von `source` regelkonform auf `target`."""
        entry = self._top_entry(source)
        px, py = self._center(entry)
        target_entry = self._top_entry(target)
        tx, ty = self._center(target_entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, tx - px, ty - py)
        self.win._on_drag_end(None, tx - px, ty - py)


if __name__ == "__main__":
    unittest.main()
