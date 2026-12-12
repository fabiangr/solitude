#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Brett-Geometrie für Solitude: Grundriss, Platzierung und Layout-Berechnung.

Reine Berechnung ohne GTK-Bezug: das klassische Klondike-Layout (obere
Reihe Stock/Waste/Foundations, darunter 7 Spielsäulen), die Säulen-
Versätze (pile_offsets) samt dem Spielraum, aus dem sie sich speisen
(offset_budget), der feste Kartenmaßstab (CARD_SCALE) und der
Brett-Ursprung (board_origin: horizontal zentriert, oben bündig).
Das Fenster in main.py
wendet die Ergebnisse auf die Widgets an; CardWidget bezieht die
Kartengröße von hier, damit Brett-Raster und Karten dieselbe Zelle
teilen.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from .game import Card, Game, Pile

# Poker-Standardproportionen (Verhältnis 5:7) — Zellgröße des Brett-
# Rasters und Zeichengröße des CardWidget (eine Quelle für beides)
CARD_WIDTH = 70
CARD_HEIGHT = 98

COLUMN_GAP = 10  # horizontale Lücke zwischen Spalten
COLUMN_PITCH = CARD_WIDTH + COLUMN_GAP  # Spaltenraster: Kartenbreite + Lücke
TABLEAU_TOP = CARD_HEIGHT + 16  # Y-Position der 7 Spielsäulen
FACE_DOWN_OFFSET = 12  # natürlicher Versatz verdeckter Karten
FACE_UP_OFFSET = 24  # natürlicher Versatz offener Karten
FACE_DOWN_MIN = 4  # hartes Minimum verdeckt: Rücken-Streifen bleibt erkennbar

# Grundriss des Bretts in Basisgröße — Grundlage der Zentrierung und des
# Offset-Budgets: 7 Spalten breit; vertikal die längste Säule der
# klassischen Startverteilung (6 verdeckte + 1 offene Karte). Die
# Kartengröße ist mit CARD_SCALE fest. Säulen, die im Spiel weiter-
# wachsen, stauchen ihre Versätze innerhalb des offset_budget — des
# Spielraums, den das sichtbare Fenster tatsächlich hergibt (verdeckte
# Karten zuerst, pile_offsets).
BOARD_DESIGN_WIDTH = 6 * COLUMN_PITCH + CARD_WIDTH
BOARD_DESIGN_HEIGHT = TABLEAU_TOP + 6 * FACE_DOWN_OFFSET + FACE_UP_OFFSET + CARD_HEIGHT

# Offset-Budget des Grundrisses: der Versatz-Spielraum, den die längste
# Säule der Startverteilung braucht. Im Mindestfenster liefert
# offset_budget mindestens diesen Wert (das Brett passt samt Zentrierung
# vollständig hinein); vor dem ersten Layout-Pass dient er als Startwert.
DESIGN_OFFSET_BUDGET = BOARD_DESIGN_HEIGHT - TABLEAU_TOP - CARD_HEIGHT

FIT_SLACK_PX = 1  # Rundungspuffer: gerundete Kartenränder bleiben im Bereich

# Fenster-Chrome (main.py): Mindestfenstergröße ist Default-Größe und
# Spielbarkeitsgrenze; Rand um das Layout und Innenabstand zum Brett.
MIN_WINDOW_WIDTH = 800
MIN_WINDOW_HEIGHT = 600
BOARD_MARGINS = 12
BOARD_PADDING = 16

# Fester Kartenmaßstab: Kartengröße und Brett hängen NICHT von der
# aktuellen Fenstergröße ab (die Karten behalten immer dieselbe Größe).
# Der Wert ist der Maßstab, den die frühere min-fit-Skalierung im
# Standardfenster lieferte — dort limitiert die Breite:
# (800 − 2×12 Rand − 2×16 Innenabstand − Rundungspuffer) / Brettbreite.
# Karten ≈ 94×132 px, Brett ≈ 743×416 px.
CARD_SCALE = ((MIN_WINDOW_WIDTH - 2 * BOARD_MARGINS - 2 * BOARD_PADDING
               - FIT_SLACK_PX) / BOARD_DESIGN_WIDTH)


def board_origin(width: float) -> tuple[int, int]:
    """Pixel-Ursprung des Bretts: horizontal zentriert, oben bündig.

    Das Brett behält seine feste Größe (CARD_SCALE); horizontal verteilt
    sich überschüssiger Platz gleichmäßig links/rechts, vertikal sitzt
    das Brett am oberen Rand — der Platz darunter gehört den Spielsäulen
    (offset_budget). Ist der Bereich schmaler als das Brett, bleibt der
    Ursprung bei 0 — der Bereich clippt dann lediglich die Ränder (ab
    der Mindestfenstergröße tritt das nie ein).
    """
    return (
        max(0, round((width - BOARD_DESIGN_WIDTH * CARD_SCALE) / 2)),
        0,
    )


def offset_budget(available_height: float) -> float:
    """Spielraum für Säulen-Versätze in Grundriss-Pixeln.

    Maßgeblich ist der wirklich sichtbare Bereich unterhalb des Brett-
    Ursprungs: Die Säulen dürfen den unteren Viewport-Rand nie
    überschreiten, deshalb fließt der Rundungspuffer ein. Im
    Mindestfenster liegt das Budget bei DESIGN_OFFSET_BUDGET oder
    darüber — bei hohen Fenstern deutlich darüber: Zusätzlicher Platz
    kommt den Säulen zugute, statt ungenutzt zu bleiben.
    """
    return (available_height - FIT_SLACK_PX) / CARD_SCALE - TABLEAU_TOP - CARD_HEIGHT


def pile_offsets(
        face_down: int, open_count: int, budget: float
) -> tuple[float, float]:
    """Versätze (verdeckt, offen) einer Tableau-Säule im Budget.

    Natürliche Versätze, solange sie hineinpassen. Andernfalls wird
    gestaucht — nach Informationsgehalt priorisiert: Erst rücken die
    verdeckten Karten enger (bis FACE_DOWN_MIN, ein Rücken-Streifen
    bleibt erkennbar), erst danach stauchen die offenen Karten, die
    Rang und Suit zeigen müssen und deshalb weiter auseinander bleiben.
    Die Versatz-Spannen füllen das Budget exakt, damit die Säule nie
    über den sichtbaren Bereich hinauswächst; Voraussetzung ist ein
    Budget ab DESIGN_OFFSET_BUDGET (Garantie von offset_budget).
    """
    if open_count <= 1:
        return float(FACE_DOWN_OFFSET), float(FACE_UP_OFFSET)
    up_span = (open_count - 1) * FACE_UP_OFFSET
    if face_down * FACE_DOWN_OFFSET + up_span <= budget:
        return float(FACE_DOWN_OFFSET), float(FACE_UP_OFFSET)
    down = (
        max((budget - up_span) / face_down, FACE_DOWN_MIN)
        if face_down else float(FACE_DOWN_OFFSET)
    )
    up = (budget - face_down * down) / (open_count - 1)
    return down, up


def iter_positions(
        game: Game, budget: float
) -> Iterator[tuple[Card | None, int, float, Pile]]:
    """Erzeugt (Karte|None, x, y, Stapel) für das Brett im Grundriss.

    Reihenfolge wie beim Zeichnen: obere Reihe (Stock, Waste, 4
    Foundations), darunter die 7 Spielsäulen mit überlappenden
    Karten. Grundlage für den Brett-Aufbau und die Zielposition
    des Gleitens.

    Die Säulen-Versätze passen sich `budget` (offset_budget) an: Erst
    wenn die natürlichen Abstände den sichtbaren Bereich sprengen,
    wird gestaucht — verdeckte Karten zuerst (pile_offsets). So bleibt
    jede Säule stets innerhalb des sichtbaren Bereichs.
    """
    yield game.stock.top(), 0, 0, game.stock
    yield game.waste.top(), COLUMN_PITCH, 0, game.waste
    for index, foundation in enumerate(game.foundations):
        yield foundation.top(), (3 + index) * COLUMN_PITCH, 0, foundation
    for index, pile in enumerate(game.tableau):
        x = index * COLUMN_PITCH
        y: float = TABLEAU_TOP
        if pile.is_empty():
            yield None, x, y, pile
            continue
        face_down = sum(1 for card in pile if not card.face_up)
        down, up = pile_offsets(face_down, len(pile) - face_down, budget)
        for card in pile:
            yield card, x, y, pile
            y += up if card.face_up else down


def position_of(game: Game, budget: float, card: Card) -> tuple[int, float] | None:
    """Grundriss-Position einer Karte im aktuellen Spielmodell."""
    for entry_card, x, y, _pile in iter_positions(game, budget):
        if entry_card is card:
            return x, y
    return None
