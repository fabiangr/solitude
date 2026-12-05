#!/usr/bin/env python3
"""Brett-Geometrie für solitude: Grundriss, Skalierung und Layout-Berechnung.

Reine Berechnung ohne GTK-Bezug: das klassische Klondike-Layout (obere
Reihe Stock/Waste/Foundations, darunter 7 Spielsäulen), die Versätze
überlappender Karten und der min-fit-Maßstab. Das Fenster in main.py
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
FACE_DOWN_OFFSET = 12  # vertikaler Versatz verdeckter Karten
FACE_UP_OFFSET = 24  # vertikaler Versatz offener Karten

# Grundriss des Bretts in Basisgröße — Grundlage der Brett-Skalierung:
# 7 Spalten breit; vertikal die längste Säule der klassischen
# Startverteilung (6 verdeckte + 1 offene Karte). Der Grundriss ist
# bewusst FIX: Säulen, die im Spiel weiterwachsen, stauchen den Versatz
# ihrer offenen Karten (face_up_offset), statt den Maßstab zu ändern —
# die Kartengröße hängt damit ausschließlich von der Fenstergröße ab.
BOARD_DESIGN_WIDTH = 6 * COLUMN_PITCH + CARD_WIDTH
BOARD_DESIGN_HEIGHT = TABLEAU_TOP + 6 * FACE_DOWN_OFFSET + FACE_UP_OFFSET + CARD_HEIGHT

FIT_SLACK_PX = 1  # Rundungspuffer: gerundete Kartenränder bleiben im Bereich


def fit_scale(
        width: float, height: float, design_width: float, design_height: float
) -> float:
    """Größter Maßstab, der den Grundriss in den Bereich einpasst.

    Min-Fit: limitierend ist die Richtung, in der relativ zum Grundriss
    weniger Platz vorhanden ist (das Seitenverhältnis bleibt erhalten).
    Der Rundungspuffer hält die auf ganze Pixel gerundeten Kartenkanten
    innerhalb des Bereichs — sonst würde am Rand eine Kante abgeschnitten.
    """
    return min((width - FIT_SLACK_PX) / design_width,
               (height - FIT_SLACK_PX) / design_height)


def face_up_offset(open_count: int, face_down_count: int) -> float:
    """Versatz offener Karten einer Tableau-Säule (Basis-Pixel).

    Der Grundriss nimmt die längste Säule der Startverteilung auf (6
    verdeckte + 1 offene Karte). Wächst eine Säule darüber hinaus,
    stauchen sich ihre offenen Karten zusammen (mindestens 1 Pixel
    Versatz), damit die Säule innerhalb des Grundrisses bleibt und nie
    über den Fensterrand hinausragt.
    """
    if open_count <= 1:
        return float(FACE_UP_OFFSET)
    budget = (BOARD_DESIGN_HEIGHT - TABLEAU_TOP
              - face_down_count * FACE_DOWN_OFFSET - CARD_HEIGHT)
    return max(min(float(FACE_UP_OFFSET), budget / (open_count - 1)), 1.0)


def iter_positions(game: Game) -> Iterator[tuple[Card | None, int, float, Pile]]:
    """Erzeugt (Karte|None, x, y, Stapel) für das Brett im Grundriss.

    Reihenfolge wie beim Zeichnen: obere Reihe (Stock, Waste, 4
    Foundations), darunter die 7 Spielsäulen mit überlappenden
    Karten. Grundlage für den Brett-Aufbau und die Zielposition
    des Gleitens.

    Offene Karten einer Säule stauchen ihren Versatz, sobald die
    Säule über die Startverteilung hinauswächst (face_up_offset) —
    so bleibt jede Säule stets innerhalb des Brett-Grundrisses.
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
        open_pitch = face_up_offset(len(pile) - face_down, face_down)
        for card in pile:
            yield card, x, y, pile
            y += open_pitch if card.face_up else FACE_DOWN_OFFSET


def position_of(game: Game, card: Card) -> tuple[int, float] | None:
    """Grundriss-Position einer Karte im aktuellen Spielmodell."""
    for entry_card, x, y, _pile in iter_positions(game):
        if entry_card is card:
            return x, y
    return None
