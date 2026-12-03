"""Integration-Tests der Drag-&-Drop-UI mit Spielregeln.

Benötigt eine GTK-Anzeige (Display) — andernfalls werden die Tests
übersprungen. Ausführen wie tests/test_game.py.
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Gtk, GLib  # noqa: E402

from solitude.card_widget import CARD_WIDTH, CARD_HEIGHT  # noqa: E402
from solitude.game import Card, Game  # noqa: E402
from solitude.main import MyWindow, COLUMN_PITCH, TABLEAU_TOP  # noqa: E402

try:
    GTK_DISPLAY = bool(Gtk.init_check())
except Exception:  # pragma: no cover - fehlende GTK-Bindings
    GTK_DISPLAY = False


def card(suit: str, rank: str, face_up: bool = True) -> Card:
    return Card(suit, rank, face_up)


@unittest.skipUnless(GTK_DISPLAY, "GTK-Anzeige nicht verfügbar")
class UIDragTestCase(unittest.TestCase):
    """Gemeinsame Basis: Fenster mit deterministischem, geleertem Brett."""

    @classmethod
    def setUpClass(cls):
        cls.app = Gtk.Application()
        cls.app.register(None)

    def setUp(self):
        self.win = MyWindow(self.app)
        self.win.present()
        self._pump(200)
        game = self.win.game
        game.stock.clear()
        game.waste.clear()
        for pile in game.foundations:
            pile.clear()
        for pile in game.tableau:
            pile.clear()
        self.win.refresh_ui()
        self._pump(100)

    def tearDown(self):
        self.win.destroy()
        self._pump(100)

    # -- Hilfs ------------------------------------------------------------

    def _pump(self, ms: int = 200) -> None:
        deadline = GLib.get_monotonic_time() + ms * 1000
        while GLib.get_monotonic_time() < deadline:
            GLib.MainContext.default().iteration(False)
            time.sleep(0.01)

    def _top_entry(self, pile):
        return [e for e in self.win._entries if e[3] is pile][-1]

    def _center(self, entry):
        _w, x, y, _p = entry
        return ((x + CARD_WIDTH / 2) * self.win._scale,
                (y + CARD_HEIGHT / 2) * self.win._scale)

    def _drag(self, pile, dx: float, dy: float) -> None:
        """Simuliert Greifen der obersten Karte und Loslassen mit Offset."""
        entry = self._top_entry(pile)
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

    def _stock_click(self, dx: float = 0.0, dy: float = 0.0) -> None:
        entry = self._top_entry(self.win.game.stock)
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

    def _double_click(self, pile) -> None:
        """Simuliert Doppelklick auf die oberste Karte eines Stapels."""
        entry = self._top_entry(pile)
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)   # erste Taste wieder los
        self.win._on_drag_begin(None, px, py)   # zweiter Press → Doppelklick

    def _rebuild(self) -> None:
        """Brett nach manuellen Modell-Änderungen neu aufbauen."""
        self.win.refresh_ui()
        self._pump(80)

    def _fill_almost_won(self) -> None:
        """Fast gewonnen: ♠/♥/♦ komplett, ♣ bis Dame — ♣K liegt auf Tableau 0."""
        game = self.win.game
        game.foundations[0].extend(card("♠", r) for r in Game.RANKS)
        game.foundations[1].extend(card("♥", r) for r in Game.RANKS)
        game.foundations[2].extend(card("♦", r) for r in Game.RANKS)
        game.foundations[3].extend(card("♣", r) for r in Game.RANKS[:-1])
        game.tableau[0].add(card("♣", "K"))
        self._rebuild()

    # -- Nachziehstapel ---------------------------------------------------

    def test_stock_click_draws_card(self):
        game = self.win.game
        game.stock.extend([card("♠", "A", face_up=False), card("♥", "2", face_up=False)])

        self._stock_click()

        self.assertIs(game.waste.top().rank, "2")
        self.assertTrue(game.waste.top().face_up)
        self.assertEqual(len(game.stock), 1)

    def test_stock_click_with_movement_does_not_draw(self):
        game = self.win.game
        game.stock.extend([card("♠", "A", face_up=False), card("♥", "2", face_up=False)])

        self._stock_click(dx=30, dy=10)

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 2)

    def test_stock_click_recycles_waste(self):
        game = self.win.game
        game.waste.extend([card("♠", "A"), card("♥", "2"), card("♦", "3")])

        self._stock_click()

        self.assertTrue(game.waste.is_empty())
        self.assertEqual(len(game.stock), 3)
        self.assertFalse(game.stock.top().face_up)

    # -- Ziehen und Ablegen mit Regeln ------------------------------------

    def test_invalid_move_returns_card(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))  # illegales Ziel: leere Säule
        self._rebuild()

        self._drag(tableau[0], 200, 300)  # ins Leere → zurück

        self.assertIs(tableau[0].top().rank, "8")

    def test_valid_move_to_tableau(self):
        game = self.win.game
        tableau = game.tableau
        tableau[0].add(card("♠", "8"))
        tableau[1].add(card("♥", "9"))
        self._rebuild()

        entry = self._top_entry(tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(tableau[1].top().rank, "8")
        self.assertTrue(tableau[1].top().face_up)
        self.assertTrue(tableau[0].is_empty())

    def test_sequence_drag_and_flip_source(self):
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

        # Folgekarte ♠8 greifen → ganze Folge [♠8, ♥7, ♦6] zieht
        entry = [e for e in self.win._entries if e[3] is tableau[0]][1]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        # freiliegende Oberkante treffen (nicht das verdeckende oberste Blatt)
        py = (entry[2] + 6) * self.win._scale
        tx, ty = self._center(self._top_entry(tableau[1]))
        dx, dy = tx - px, ty - py

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.assertEqual(len(self.win._drag.cards), 3)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertEqual(len(tableau[1]), 4)
        self.assertIs(tableau[1].top().rank, "6")
        self.assertIs(tableau[0].top().rank, "5")
        self.assertTrue(tableau[0].top().face_up, "Quelle muss aufdecken")

    def test_face_down_card_not_draggable(self):
        game = self.win.game
        tableau = game.tableau[2]
        tableau.extend([card("♣", "5", face_up=False), card("♥", "4")])
        self._rebuild()

        entry = [e for e in self.win._entries if e[3] is tableau][0]
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, 50, 50)
        self.win._on_drag_end(None, 50, 50)

        self.assertIsNone(self.win._drag)
        self.assertEqual(len(tableau), 2)

    # -- Ablage per optischer Überlappung -----------------------------------

    def test_drop_on_overlap_without_cursor_on_target(self):
        """Karte landet, sobald sie den Zielstapel überlappt.

        Der Cursor bleibt dabei außerhalb aller Stapel — entscheidend
        ist die Überlappung der Schwebekarte, nicht die Cursor-Position.
        """
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # Schwebekarte ragt unten in den Foundation-Slot (3. Spalte);
        # der Cursor (Kartenmitte) bleibt zwischen den Stapelreihen
        dx = 3 * COLUMN_PITCH * self.win._scale
        dy = (60 - TABLEAU_TOP) * self.win._scale
        self.assertIsNone(
            self.win._entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[0].is_empty())

    def test_overlap_prefers_matching_pile(self):
        """Überlappt die Karte mehrere Stapel, gewinnt der regelkonforme.

        Der Cursor liegt dabei auf dem (ungültigen) leeren Tableau-Slot,
        der die größere Überlappung hat — abgelegt wird trotzdem auf der
        Foundation, die die Karte ebenfalls überlappt.
        """
        game = self.win.game
        game.tableau[0].add(card("♠", "A"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        dx = 3 * COLUMN_PITCH * self.win._scale
        dy = (80 - TABLEAU_TOP) * self.win._scale
        hit = self.win._entry_at(px + dx, py + dy)
        assert hit is not None
        self.assertIs(
            hit[3], game.tableau[3],
            "Vorbedingung: Cursor liegt auf dem unpassenden Slot",
        )

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertTrue(game.tableau[3].is_empty())

    def test_overlap_with_non_target_pile_restores(self):
        """Auf Stock/Waste wird auch bei Überlappung nicht abgelegt."""
        game = self.win.game
        game.waste.add(card("♦", "5"))
        game.tableau[0].add(card("♠", "8"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        # ♠8 in den Waste schieben (dorthin wird nie abgelegt)
        dx = COLUMN_PITCH * self.win._scale
        dy = (40 - TABLEAU_TOP) * self.win._scale

        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertIsNone(self.win._drag)
        self.assertIs(game.tableau[0].top().rank, "8")
        self.assertIs(game.waste.top().rank, "5")

    def test_sequence_counts_when_lower_cards_overlap(self):
        """Bei Folgen zählt die ganze Schwebekarte, nicht nur das oberste Blatt."""
        game = self.win.game
        tableau = game.tableau
        tableau[0].extend([card("♠", "8"), card("♥", "7")])
        tableau[2].add(card("♥", "9"))
        self._rebuild()

        # ♠8 an der freiliegenden Oberkante greifen (nicht das
        # verdeckende oberste Blatt ♥7)
        entry = [e for e in self.win._entries if e[3] is tableau[0]][0]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        py = (entry[2] + 6) * self.win._scale
        # Folge so weit anheben, dass nur die unterste Karte (♥7) das
        # oberste Blatt des Ziels überlappt; Cursor über leerem Bereich
        dx = 2 * COLUMN_PITCH * self.win._scale
        dy = -TABLEAU_TOP * self.win._scale
        self.assertIsNone(
            self.win._entry_at(px + dx, py + dy),
            "Vorbedingung: Cursor liegt auf keinem Stapel",
        )

        self.win._on_drag_begin(None, px, py)
        assert self.win._drag is not None
        self.assertEqual(len(self.win._drag.cards), 2)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)

        self.assertEqual(len(tableau[2]), 3)
        self.assertIs(tableau[2].top().rank, "7")
        self.assertTrue(tableau[0].is_empty())

    # -- Doppelklick: Karte auf die passende Foundation ----------------------

    def test_double_click_moves_tableau_card_to_foundation(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].extend([card("♣", "5", face_up=False), card("♥", "3")])
        self._rebuild()

        self._double_click(game.tableau[0])

        self.assertIs(game.foundations[0].top().rank, "3")
        self.assertTrue(game.tableau[0].top().face_up, "Quelle muss aufdecken")
        self.assertIsNone(self.win._drag)

    def test_double_click_moves_waste_card_to_foundation(self):
        game = self.win.game
        game.foundations[2].add(card("♦", "8"))
        game.waste.add(card("♦", "9"))
        self._rebuild()

        self._double_click(game.waste)

        self.assertIs(game.foundations[2].top().rank, "9")
        self.assertTrue(game.waste.is_empty())
        self.assertIsNone(self.win._drag)

    def test_double_click_without_fitting_foundation_does_nothing(self):
        game = self.win.game
        game.tableau[0].add(card("♠", "5"))
        self._rebuild()

        self._double_click(game.tableau[0])
        # zweiter Press mündet nach fehlgeschlagener Auto-Ablage im Drag
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "5")
        self.assertIsNone(self.win._drag)

    def test_double_click_on_foundation_card_does_nothing(self):
        """Karten auf Foundations bleiben, wo sie sind (kein Ass-Springen)."""
        game = self.win.game
        game.foundations[0].add(card("♠", "A"))
        self._rebuild()

        self._double_click(game.foundations[0])
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertEqual(len(game.foundations[0]), 1)
        self.assertIs(game.foundations[0].top().rank, "A")
        self.assertIsNone(self.win._drag)

    def test_double_click_on_buried_card_does_nothing(self):
        """Nur einzelne, oberste Karten werden befördert."""
        game = self.win.game
        game.tableau[0].extend([card("♥", "3"), card("♠", "2")])
        self._rebuild()

        # freiliegende Oberkante von ♥3 treffen (♠2 verdeckt den Rest)
        entry = [e for e in self.win._entries if e[3] is game.tableau[0]][0]
        px = (entry[1] + CARD_WIDTH / 2) * self.win._scale
        py = (entry[2] + 6) * self.win._scale
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertIs(game.tableau[0].top().rank, "2")
        self.assertIsNone(self.win._drag)

    def test_double_click_requires_quick_second_press(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        # vorigen Press künstlich altern: der zweite zählt nicht mehr
        assert self.win._last_press is not None
        last_time, last_x, last_y = self.win._last_press
        self.win._last_press = (last_time - 10.0, last_x, last_y)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)

    def test_double_click_requires_nearby_presses(self):
        game = self.win.game
        game.foundations[0].add(card("♥", "2"))
        game.tableau[0].add(card("♥", "3"))
        self._rebuild()

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_end(None, 0.0, 0.0)
        self.win._on_drag_begin(None, px + 30, py)  # zu weit weg
        self.win._on_drag_end(None, 0.0, 0.0)

        self.assertIs(game.foundations[0].top().rank, "2")
        self.assertIs(game.tableau[0].top().rank, "3")
        self.assertIsNone(self.win._drag)

    # -- Aufdeckung der Quellsäule -----------------------------------------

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
        self.assertTrue(tableau[0].top().face_up, "nach erfolgreichem Ablegen aufgedeckt")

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

    # -- Gewinnbedingung ---------------------------------------------------

    def test_drop_on_source_does_not_win(self):
        self._fill_almost_won()
        game = self.win.game

        self._drag(game.tableau[0], 0, 0)  # ablegen auf der Quelle → zurück

        self.assertFalse(game.is_won)
        self.assertFalse(self.win._win_dialog_open)

    def test_win_via_foundation_drop_shows_dialog(self):
        self._fill_almost_won()
        game = self.win.game

        entry = self._top_entry(game.tableau[0])
        px, py = self._center(entry)
        tx, ty = self._center(self._top_entry(game.foundations[3]))
        dx, dy = tx - px, ty - py
        self.win._on_drag_begin(None, px, py)
        self.win._on_drag_update(None, dx, dy)
        self.win._on_drag_end(None, dx, dy)
        self._pump(100)

        self.assertTrue(game.is_won)
        self.assertTrue(self.win._win_dialog_open)
        if self.win._win_dialog is not None:
            self.win._win_dialog.close()

    def test_new_game_resets_win_dialog(self):
        self.win._win_dialog_open = True
        self.win.new_game()
        self.assertFalse(self.win._win_dialog_open)


if __name__ == "__main__":
    unittest.main()
