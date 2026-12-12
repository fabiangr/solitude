# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gemeinsame Helfer für die Spielmechanik-Tests (GTK-frei).

Die Testfälle liegen in thematischen Dateien tests/<thema>.py; die
Testmethoden tragen das Präfix `should_` (Konvention siehe
run_parallel.TEST_METHOD_PREFIX). Ausführen:

    python tests/run_parallel.py        (parallel, Default: min(Kerne, 4))
    python tests/run_parallel.py -j 1   (sequenziell)
oder
    meson test -C build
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
    """Leeres Spiel ohne Austeilen für deterministische Tests."""
    return Game(deal=False)


def card(suit: str, rank: str, face_up: bool = True) -> Card:
    """Karte in Kurzschreibweise."""
    return Card(suit, rank, face_up)
