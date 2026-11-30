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
from solitude.main import MyWindow  # noqa: E402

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
