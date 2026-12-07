#!/usr/bin/env python3
"""Brett-Geometrie für Solitude: Grundriss, Skalierung und Layout-Berechnung.

Reine Berechnung ohne GTK-Bezug: das klassische Klondike-Layout (obere
Reihe Stock/Waste/Foundations, darunter 7 Spielsäulen), die Säulen-
Versätze (pile_offsets) samt dem Spielraum, aus dem sie sich speisen
(offset_budget), und der min-fit-Maßstab. Das Fenster in main.py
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

# Grundriss des Bretts in Basisgröße — Grundlage der Brett-Skalierung:
# 7 Spalten breit; vertikal die längste Säule der klassischen
# Startverteilung (6 verdeckte + 1 offene Karte). Der Grundriss ist
# bewusst FIX: Die Kartengröße hängt ausschließlich von der Fenstergröße
# ab. Säulen, die im Spiel weiterwachsen, stauchen ihre Versätze
# innerhalb des offset_budget — des Spielraums, den das sichtbare
# Fenster tatsächlich hergibt (verdeckte Karten zuerst, pile_offsets).
BOARD_DESIGN_WIDTH = 6 * COLUMN_PITCH + CARD_WIDTH
BOARD_DESIGN_HEIGHT = TABLEAU_TOP + 6 * FACE_DOWN_OFFSET + FACE_UP_OFFSET + CARD_HEIGHT

# Offset-Budget des Grundrisses: der Versatz-Spielraum, den die längste
# Säule der Startverteilung braucht. offset_budget liefert stets mindestens
# diesen Wert (fit_scale staucht den Grundriss nie unter seine Höhe);
# vor dem ersten Layout-Pass dient er als Startwert.
DESIGN_OFFSET_BUDGET = BOARD_DESIGN_HEIGHT - TABLEAU_TOP - CARD_HEIGHT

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


def offset_budget(viewport_height: float, scale: float) -> float:
    """Spielraum für Säulen-Versätze in Grundriss-Pixeln.

    Maßgeblich ist der wirklich sichtbare Bereich: Die Säulen dürfen
    den unteren Viewport-Rand nie überschreiten, deshalb fließt der
    Rundungspuffer ein. Da fit_scale den Grundriss nie über seine Höhe
    hinaus staucht, liegt das Budget stets bei DESIGN_OFFSET_BUDGET
    oder darüber — bei hohen Fenstern deutlich darüber: Zusätzlicher
    Platz kommt den Säulen zugute, statt ungenutzt zu bleiben.
    """
    return (viewport_height - FIT_SLACK_PX) / scale - TABLEAU_TOP - CARD_HEIGHT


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
