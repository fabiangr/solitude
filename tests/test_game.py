"""Unit-Tests der Klondike-Spielmechanik (Modell, GTK-frei).

Ausführen:  python -m unittest discover -s tests
oder:       meson test -C builddir
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from solitude.game import Card, Game, Foundation, Stock, Waste


def fresh_game() -> Game:
    """Spiel mit geleerten Stapeln für deterministische Tests."""
    game = Game()
    game.stock.clear()
    game.waste.clear()
    for pile in game.foundations:
        pile.clear()
    for pile in game.tableau:
        pile.clear()
    return game


def card(suit: str, rank: str, face_up: bool = True) -> Card:
    return Card(suit, rank, face_up)


class TestDrawFromStock(unittest.TestCase):
    """Klick auf den Nachziehstapel: Karte ziehen, Recycling bei Leere."""

    def setUp(self):
        self.game = fresh_game()

    def test_draw_moves_top_card_face_up_to_waste(self):
        a, b = card("♠", "A"), card("♥", "2")
        self.game.stock.extend([a, b])  # top = b

        self.game.draw_from_stock()

        self.assertIs(self.game.waste.top(), b)
        self.assertTrue(b.face_up)
        self.assertEqual(len(self.game.stock), 1)
        self.assertIs(self.game.stock.top(), a)

    def test_draw_flips_waste_top_face_down_on_recycle(self):
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        self.game.waste.extend(waste)  # top = ♦3 (zuletzt gezogen)

        self.game.draw_from_stock()  # Recycling

        self.assertTrue(self.game.waste.is_empty())
        self.assertEqual(len(self.game.stock), 3)
        # Recycling kehrt die Reihenfolge um: die zuerst gezogene Karte
        # wird beim nächsten Zug wieder zuerst gezogen
        self.assertIs(self.game.stock.top(), waste[0])
        self.assertFalse(self.game.stock.top().face_up)

    def test_recycle_repeats_draw_order(self):
        waste = [card("♠", "A"), card("♥", "2"), card("♦", "3")]
        self.game.waste.extend(waste)
        self.game.draw_from_stock()  # Recycling
        self.game.draw_from_stock()  # erster Zug des neuen Zyklus

        self.assertIs(self.game.waste.top(), waste[0])

    def test_draw_with_both_empty_does_nothing(self):
        self.game.draw_from_stock()
        self.assertTrue(self.game.stock.is_empty())
        self.assertTrue(self.game.waste.is_empty())

    def test_draw_keeps_recycled_cards_hidden(self):
        self.game.waste.extend([card("♠", "A"), card("♥", "2")])
        self.game.draw_from_stock()  # Recycling
        self.game.draw_from_stock()  # zieht ♠A wieder offen

        self.assertIs(self.game.waste.top().suit, "♠")
        self.assertTrue(self.game.waste.top().face_up)
        # die verbleibende recycelte Karte bleibt verdeckt
        self.assertFalse(list(self.game.stock)[0].face_up)


class TestTakeSequence(unittest.TestCase):
    """Ziehregeln: welche Karten dürfen vom Stapel aufgenommen werden?"""

    def setUp(self):
        self.game = fresh_game()

    def test_tableau_top_card_only(self):
        pile = self.game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertEqual(self.game.take_sequence(pile, pile.top()), [pile.top()])

    def test_tableau_open_sequence_from_any_open_card(self):
        pile = self.game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8"),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)

        self.assertEqual(self.game.take_sequence(pile, cards[1]), cards[1:])

    def test_tableau_rejects_face_down_card(self):
        pile = self.game.tableau[2]
        pile.extend([card("♠", "5", face_up=False), card("♥", "4")])

        self.assertEqual(self.game.take_sequence(pile, list(pile)[0]), [])

    def test_tableau_rejects_broken_sequence(self):
        pile = self.game.tableau[3]
        # künstlich: zwei offene Karten ohne fortlaufende Folge
        pile.extend([card("♠", "5", face_up=False), card("♥", "8"), card("♠", "3")])
        cards = list(pile)

        self.assertEqual(self.game.take_sequence(pile, cards[1]), [])

    def test_waste_only_top(self):
        waste = [card("♠", "2"), card("♥", "5")]
        self.game.waste.extend(waste)

        self.assertEqual(self.game.take_sequence(self.game.waste, waste[0]), [])
        self.assertEqual(
            self.game.take_sequence(self.game.waste, self.game.waste.top()),
            [self.game.waste.top()],
        )

    def test_foundation_top_only(self):
        foundation = self.game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertEqual(self.game.take_sequence(foundation, list(foundation)[0]), [])
        self.assertEqual(
            self.game.take_sequence(foundation, foundation.top()), [foundation.top()]
        )

    def test_stock_never_takable(self):
        self.game.stock.extend([card("♠", "9", face_up=False)])

        self.assertEqual(
            self.game.take_sequence(self.game.stock, self.game.stock.top()), []
        )

    def test_empty_pile_yields_empty(self):
        self.assertEqual(self.game.take_sequence(self.game.tableau[0], None), [])


class TestCanDrop(unittest.TestCase):
    """Ablegregeln: Foundation baut auf, Tableau baut ab und wechselt Farben."""

    def setUp(self):
        self.game = fresh_game()

    def test_foundation_empty_needs_ace(self):
        foundation = self.game.foundations[0]
        self.assertTrue(self.game.can_drop(foundation, [card("♦", "A")]))
        self.assertFalse(self.game.can_drop(foundation, [card("♦", "2")]))

    def test_foundation_follows_same_suit_rank_up(self):
        foundation = self.game.foundations[0]
        foundation.add(card("♠", "A"))
        self.assertTrue(self.game.can_drop(foundation, [card("♠", "2")]))
        self.assertFalse(self.game.can_drop(foundation, [card("♠", "3")]))
        self.assertFalse(self.game.can_drop(foundation, [card("♥", "2")]))

    def test_foundation_rejects_multi_card(self):
        foundation = self.game.foundations[0]
        foundation.add(card("♠", "A"))
        self.assertFalse(
            self.game.can_drop(foundation, [card("♠", "2"), card("♠", "3")])
        )

    def test_tableau_empty_needs_king(self):
        tableau = self.game.tableau[0]
        self.assertTrue(self.game.can_drop(tableau, [card("♠", "K")]))
        self.assertFalse(self.game.can_drop(tableau, [card("♥", "Q")]))
        # Sequenz mit Königsstart ist auch erlaubt
        self.assertTrue(
            self.game.can_drop(tableau, [card("♥", "K"), card("♠", "Q")])
        )

    def test_tableau_alternating_colors_descending(self):
        tableau = self.game.tableau[1]
        tableau.add(card("♥", "9"))
        self.assertTrue(self.game.can_drop(tableau, [card("♠", "8")]))
        self.assertTrue(self.game.can_drop(tableau, [card("♣", "8")]))
        # gleiche Farbe (rot auf rot bzw. schwarz auf schwarz)
        self.assertFalse(self.game.can_drop(tableau, [card("♦", "8")]))
        self.assertFalse(self.game.can_drop(tableau, [card("♥", "8")]))
        # falscher Rang
        self.assertFalse(self.game.can_drop(tableau, [card("♠", "7")]))
        # Karte auf gleicher Farbe
        tableau.add(card("♠", "8"))
        self.assertFalse(self.game.can_drop(tableau, [card("♦", "8")]))

    def test_tableau_rejects_wrong_first_of_sequence(self):
        tableau = self.game.tableau[2]
        tableau.add(card("♥", "9"))
        # erste Karte der Folge muss passen, nicht nur die oberste
        self.assertFalse(
            self.game.can_drop(tableau, [card("♠", "6"), card("♦", "5")])
        )
        self.assertTrue(self.game.can_drop(tableau, [card("♠", "8"), card("♦", "7")]))

    def test_rejects_stock_and_waste_as_target(self):
        self.assertFalse(self.game.can_drop(self.game.stock, [card("♠", "K")]))
        self.assertFalse(self.game.can_drop(self.game.waste, [card("♠", "K")]))

    def test_rejects_empty_card_list(self):
        self.assertFalse(self.game.can_drop(self.game.tableau[0], []))


class TestRemoveCards(unittest.TestCase):
    """Entnahme von Karten — die Aufdeckung passiert erst durch
    reveal_tableau_top bei erfolgreichem Ablegen."""

    def setUp(self):
        self.game = fresh_game()

    def test_remove_top_from_tableau_keeps_new_top_hidden(self):
        pile = self.game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3", face_up=False), card("♦", "2")])

        self.assertTrue(self.game.remove_cards(pile, [pile.top()]))

        self.assertEqual(len(pile), 2)
        self.assertFalse(pile.top().face_up, "Aufdeckung erst bei erfolgreichem Ablegen")
        self.assertEqual(pile.top().rank, "3")
        # die Aufdeckung erfolgt explizit
        self.game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def test_remove_sequence_from_tableau(self):
        pile = self.game.tableau[1]
        pile.extend(
            [
                card("♠", "9", face_up=False),
                card("♥", "8", face_up=False),
                card("♠", "7"),
                card("♦", "6"),
            ]
        )
        cards = list(pile)[1:]

        self.assertTrue(self.game.remove_cards(pile, cards))

        self.assertEqual(len(pile), 1)
        self.assertEqual(pile.top().rank, "9")
        self.assertFalse(pile.top().face_up)
        self.game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up)

    def test_remove_from_foundation_keeps_top_open(self):
        foundation = self.game.foundations[0]
        foundation.extend([card("♠", "A"), card("♠", "2")])

        self.assertTrue(self.game.remove_cards(foundation, [foundation.top()]))

        self.assertTrue(foundation.top().face_up)
        self.assertEqual(foundation.top().rank, "A")

    def test_remove_rejects_mismatch(self):
        pile = self.game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3")])

        self.assertFalse(self.game.remove_cards(pile, [card("♣", "9")]))
        self.assertEqual(len(pile), 2)


class TestRevealTableauTop(unittest.TestCase):
    """Aufdeckung der Quellsäule — nur bei Tableau und nur explizit."""

    def setUp(self):
        self.game = fresh_game()

    def test_reveals_hidden_top(self):
        pile = self.game.tableau[0]
        pile.extend([card("♠", "7", face_up=False), card("♥", "3", face_up=False)])

        self.game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)
        self.assertEqual(pile.top().rank, "3")

    def test_keeps_already_open_top(self):
        pile = self.game.tableau[1]
        pile.add(card("♥", "9"))

        self.game.reveal_tableau_top(pile)

        self.assertTrue(pile.top().face_up)

    def test_leaves_non_tableau_piles_untouched(self):
        self.game.stock.extend([card("♠", "9", face_up=False)])
        self.game.waste.add(card("♥", "2"))
        self.game.foundations[0].add(card("♦", "A"))

        for pile in (self.game.stock, self.game.waste, self.game.foundations[0]):
            self.game.reveal_tableau_top(pile)

        self.assertFalse(self.game.stock.top().face_up, "Stock bleibt verdeckt")
        self.assertTrue(self.game.waste.top().face_up)
        self.assertTrue(self.game.foundations[0].top().face_up)

    def test_empty_pile_is_ignored(self):
        pile = self.game.tableau[2]

        self.game.reveal_tableau_top(pile)  # darf nicht werfen

        self.assertTrue(pile.is_empty())


class TestDropAndRestore(unittest.TestCase):
    """Regelkonformes Ablegen und Zurücklegen abgebrochener Drags."""

    def setUp(self):
        self.game = fresh_game()

    def test_drop_cards_validates_and_appends(self):
        foundation = self.game.foundations[0]
        foundation.add(card("♠", "A"))

        self.assertFalse(self.game.drop_cards(foundation, [card("♥", "2")]))
        self.assertEqual(len(foundation), 1)

        self.assertTrue(self.game.drop_cards(foundation, [card("♠", "2")]))
        self.assertEqual(foundation.top().rank, "2")

    def test_drop_cards_appends_sequence_in_order(self):
        tableau = self.game.tableau[0]
        tableau.add(card("♥", "9"))

        seq = [card("♠", "8"), card("♦", "7")]
        self.assertTrue(self.game.drop_cards(tableau, seq))
        self.assertIs(tableau.top(), seq[-1])
        self.assertEqual([c.rank for c in tableau], ["9", "8", "7"])

    def test_restore_cards_returns_to_source(self):
        pile = self.game.tableau[1]
        pile.extend([card("♠", "9", face_up=False)])
        seq = [card("♥", "8"), card("♠", "7")]

        self.game.restore_cards(pile, seq)

        self.assertEqual(len(pile), 3)
        self.assertIs(pile.top(), seq[-1])


class TestWinCondition(unittest.TestCase):
    """Gewinnbedingung: alle 52 Karten auf den vier Foundations."""

    def setUp(self):
        self.game = fresh_game()

    def test_fresh_game_not_won(self):
        self.assertFalse(self.game.is_won)

    def test_full_foundations_win(self):
        for foundation, suit in zip(self.game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])

        self.assertTrue(self.game.is_won)

    def test_one_card_missing_not_won(self):
        for foundation, suit in zip(self.game.foundations, Game.SUITS):
            foundation.extend([card(suit, rank) for rank in Game.RANKS])
        missing = self.game.foundations[3].take_top()
        self.game.tableau[0].add(missing)

        self.assertFalse(self.game.is_won)


class TestRealisticMoves(unittest.TestCase):
    """Integration: typische Zugketten über die Modell-API."""

    def setUp(self):
        self.game = fresh_game()

    def test_tableau_to_foundation_and_back(self):
        foundation = self.game.foundations[0]
        pile = self.game.tableau[0]
        pile.extend([card("♣", "5", face_up=False), card("♦", "A")])

        seq = self.game.take_sequence(pile, pile.top())
        self.assertEqual(len(seq), 1)
        self.assertTrue(self.game.remove_cards(pile, seq))
        self.assertFalse(pile.top().face_up, "Aufdeckung erst beim erfolgreichen Ablegen")
        self.assertEqual(pile.top().rank, "5")

        self.assertTrue(self.game.drop_cards(foundation, seq))
        self.game.reveal_tableau_top(pile)
        self.assertTrue(pile.top().face_up, "♣5 muss nach erfolgreichem Ablegen aufgedeckt sein")
        self.assertEqual(pile.top().rank, "5")
        self.assertFalse(self.game.is_won)

        # Rückbau: Ass darf von der Foundation zurück auf den Tisch
        back = self.game.take_sequence(foundation, foundation.top())
        self.assertTrue(self.game.remove_cards(foundation, back))
        self.game.tableau[2].add(card("♠", "2"))
        self.assertTrue(self.game.can_drop(self.game.tableau[2], back))

    def test_draw_and_play_from_waste(self):
        self.game.stock.extend([card("♦", "A"), card("♥", "7")])
        self.game.draw_from_stock()

        seq = self.game.take_sequence(self.game.waste, self.game.waste.top())
        self.assertEqual(len(seq), 1)

        tableau = self.game.tableau[0]
        tableau.add(card("♠", "8"))
        self.assertTrue(self.game.can_drop(tableau, seq))
        self.assertTrue(self.game.drop_cards(tableau, seq))
        self.assertTrue(tableau.top().face_up)


if __name__ == "__main__":
    unittest.main()
