"""UI: Der Zeiger zeigt an, wo etwas passiert (Interaktions-Rückmeldung).

Offene Karten sind greifbar („grab“), der Nachziehstapel ist anklickbar
(„pointer“) — auch als leerer Platz, weil er dann den Ablagestapel
zurückdreht. Verdeckte Karten behalten den Standardzeiger.
"""
import unittest

from ui_support import UIDragTestCase, card


class TestInteractionCursor(UIDragTestCase):
    def _cursor(self, pile):
        return self._top_entry(pile)[0].get_cursor()

    def test_open_card_is_grabbable(self):
        game = self.win.game
        game.tableau[0].add(card("♦", "9"))
        self._rebuild()

        self.assertIsNotNone(self._cursor(game.tableau[0]))

    def test_face_down_card_keeps_default_cursor(self):
        game = self.win.game
        game.tableau[0].add(card("♦", "9", face_up=False))
        self._rebuild()

        self.assertIsNone(self._cursor(game.tableau[0]))

    def test_stock_is_clickable_even_when_empty(self):
        game = self.win.game
        self._rebuild()

        self.assertIsNotNone(self._cursor(game.stock))


if __name__ == "__main__":
    unittest.main()
