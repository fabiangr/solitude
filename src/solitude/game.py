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
        self.ident = f"{rank}{suit}"

    def __repr__(self):
        return self.ident if self.face_up else f"{self.ident}?"

    def __str__(self):
        return self.ident

    @property
    def color(self) -> str:
        return "red" if self.suit in ("♥", "♦") else "black"

    def flip(self, face_up: bool = True) -> None:
        """Setzt die Sichtbarkeit der Karte."""
        self.face_up = face_up


class Deck:
    """Standard-Spiel mit 52 Karten; kann gemischt und ausgeteilt werden."""

    def __init__(self):
        self.cards: list[Card] = []
        self._build()

    def _build(self):
        self.cards = [Card(suit, rank) for suit in SUITS for rank in RANKS]

    def shuffle(self):
        random.shuffle(self.cards)

    def deal(self, n: int = 1) -> list[Card]:
        """Zieht n Karten vom Ende des Decks (oben vom Stapel)."""
        if n > len(self.cards):
            raise ValueError("Not enough cards in the deck")
        return [self.cards.pop() for _ in range(n)]


# ---------------------------------------------------------------------------
# Stapel
# ---------------------------------------------------------------------------


class Pile:
    """Geordneter Kartenstapel; oben = Ende der Kartenliste."""

    def __init__(self, label: str = ""):
        self.label = label
        self.cards: list[Card] = []

    def __len__(self) -> int:
        return len(self.cards)

    def __iter__(self):
        return iter(self.cards)

    def __repr__(self):
        name = type(self).__name__
        suffix = f" ({self.label})" if self.label else ""
        return f"<{name}{suffix}: {len(self.cards)} Karten>"

    def is_empty(self) -> bool:
        return not self.cards

    def top(self) -> "Card | None":
        """Oberste Karte oder None bei leerem Stapel."""
        return self.cards[-1] if self.cards else None

    def add(self, card: Card) -> None:
        """Legt eine Karte oben auf den Stapel."""
        self.cards.append(card)

    def take_top(self) -> "Card | None":
        """Nimmt die oberste Karte vom Stapel (None wenn leer)."""
        return self.cards.pop() if self.cards else None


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
        self.deck: "Deck | None" = None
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
            pile.cards.clear()
        for pile in self.foundations:
            pile.cards.clear()
        self.waste.cards.clear()

        for index, pile in enumerate(self.tableau):
            dealt = deck.deal(index + 1)
            for card in dealt[:-1]:
                card.flip(False)
            dealt[-1].flip(True)
            pile.cards = dealt

        # Rest des Decks liegt verdeckt als Nachziehstapel
        self.stock.cards = deck.cards
        self.deck = deck
