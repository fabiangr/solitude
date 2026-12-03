"""Gemeinsame Helfer für die Spielmechanik-Tests (GTK-frei).

Jeder Testfall liegt in einer eigenen Datei tests/should_*.py. Ausführen:

    python tests/run_parallel.py        (parallel, Default: alle Kerne)
    python -m unittest discover -s tests -p 'should_*.py'   (sequenziell)
oder
    meson test -C builddir
"""
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from solitude.game import Card, Game  # noqa: E402


def clear_table(game: Game) -> None:
    """Leert alle Stapel eines Spiels (für deterministische Tests)."""
    game.stock.clear()
    game.waste.clear()
    for pile in game.foundations:
        pile.clear()
    for pile in game.tableau:
        pile.clear()


def fresh_game() -> Game:
    """Neues Spiel mit geleerten Stapeln für deterministische Tests."""
    game = Game()
    clear_table(game)
    return game


def card(suit: str, rank: str, face_up: bool = True) -> Card:
    """Karte in Kurzschreibweise."""
    return Card(suit, rank, face_up)
