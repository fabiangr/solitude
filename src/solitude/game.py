#!/usr/bin/env python3
"""Spielmodell für solitude (Iteration 5, 2026-11-30).

Reines Datenmodell ohne GTK-Bezug: Karten und Stapeltypen (Stock,
Waste, Foundation, TableauPile) plus die klassische Klondike-
Ausgangsaufteilung. Das UI in main.py liest ausschließlich diesen
Zustand; Zugregeln und -validierung folgen in Iteration 6.
"""

import random

# ---------------------------------------------------------------------------
# Karten
# ---------------------------------------------------------------------------

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


class Card:
    """Eine einzelne Spielkarte mit Suit, Rang und Sichtbarkeit."""

    def __init__(self, suit: str, rank: str, face_up: bool = False):
        self.suit = suit
        self.rank = rank
        self.face_up = face_up

    def __repr__(self) -> str:
        return self.ident if self.face_up else f"{self.ident}?"

    def __str__(self) -> str:
        return self.ident

    @property
    def ident(self) -> str:
        """Kurzbezeichner der Karte, z. B. 'Q♠' oder '10♥'."""
        return f"{self.rank}{self.suit}"

    @property
    def color(self) -> str:
        """Farbe der Karte ('red' oder 'black'), abgeleitet aus dem Suit."""
        return "red" if self.suit in ("♥", "♦") else "black"

    def flip(self, face_up: bool = True) -> None:
        """Setzt die Sichtbarkeit der Karte."""
        self.face_up = face_up


class Deck:
    """Standard-Spiel mit 52 Karten; kann gemischt und ausgeteilt werden."""

    def __init__(self):
        self._cards: list[Card] = []
        self._build()

    def __len__(self) -> int:
        return len(self._cards)

    def _build(self) -> None:
        self._cards = [Card(suit, rank) for suit in SUITS for rank in RANKS]

    def shuffle(self) -> None:
        random.shuffle(self._cards)

    def deal(self, n: int = 1) -> list[Card]:
        """Zieht n Karten vom Ende des Decks (oben vom Stapel)."""
        if n > len(self._cards):
            raise ValueError("Nicht genug Karten im Deck")
        return [self._cards.pop() for _ in range(n)]

    def deal_all(self) -> list[Card]:
        """Zieht alle verbleibenden Karten vom Deck."""
        return self.deal(len(self._cards))


# ---------------------------------------------------------------------------
# Stapel
# ---------------------------------------------------------------------------


class Pile:
    """Geordneter Kartenstapel; oben = Ende der Kartenliste.

    Die interne Kartenliste ist gekapselt: Änderungen laufen über die
    Methoden (add, extend, take_top, clear), Lesezugriff über
    Iteration, len(), top() und is_empty().
    """

    def __init__(self):
        self._cards: list[Card] = []

    def __len__(self) -> int:
        return len(self._cards)

    def __iter__(self):
        return iter(self._cards)

    def __repr__(self) -> str:
        return f"<{type(self).__name__}: {len(self._cards)} Karten>"

    def is_empty(self) -> bool:
        return not self._cards

    def top(self) -> Card | None:
        """Oberste Karte oder None bei leerem Stapel."""
        return self._cards[-1] if self._cards else None

    def add(self, card: Card) -> None:
        """Legt eine Karte oben auf den Stapel."""
        self._cards.append(card)

    def extend(self, cards: list[Card]) -> None:
        """Legt mehrere Karten in Reihenfolge auf den Stapel."""
        self._cards.extend(cards)

    def take_top(self) -> Card | None:
        """Nimmt die oberste Karte vom Stapel (None wenn leer)."""
        return self._cards.pop() if self._cards else None

    def clear(self) -> None:
        """Entfernt alle Karten vom Stapel."""
        self._cards.clear()


class Stock(Pile):
    """Nachziehstapel: verbleibende, verdeckte Karten."""


class Waste(Pile):
    """Ablagestapel: vom Stock gezogene Karten."""


class Foundation(Pile):
    """Zielstapel: Aufbau Ass → König (Regeln ab Iteration 6)."""


class TableauPile(Pile):
    """Spielsäule: Folge aus verdeckten und offenen Karten."""


# ---------------------------------------------------------------------------
# Spiel
# ---------------------------------------------------------------------------


class Game:
    """Kompletter Spielzustand: Stock, Waste, 4 Foundations, 7 Tableau."""

    FOUNDATION_COUNT = 4
    TABLEAU_COUNT = 7

    def __init__(self):
        self.stock = Stock()
        self.waste = Waste()
        self.foundations: list[Foundation] = [
            Foundation() for _ in range(self.FOUNDATION_COUNT)
        ]
        self.tableau: list[TableauPile] = [
            TableauPile() for _ in range(self.TABLEAU_COUNT)
        ]
        self.new_game()

    def new_game(self) -> None:
        """Mischt neu und teilt die klassische Klondike-Aufteilung aus.

        Säule i erhält i + 1 Karten; alle bis auf die oberste liegen
        verdeckt. Die übrigen 24 Karten liegen verdeckt im Stock,
        Waste und die Foundations starten leer.
        """
        deck = Deck()
        deck.shuffle()

        for pile in self.tableau:
            pile.clear()
        for pile in self.foundations:
            pile.clear()
        self.waste.clear()
        self.stock.clear()

        for index, pile in enumerate(self.tableau):
            dealt = deck.deal(index + 1)
            dealt[-1].flip(True)  # oberste Karte offen, Rest bleibt verdeckt
            pile.extend(dealt)

        # Rest des Decks liegt verdeckt als Nachziehstapel
        self.stock.extend(deck.deal_all())
