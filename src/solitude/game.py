#!/usr/bin/env python3
"""Spielmodell für solitude: Karten, Stapel und Klondike-Regeln.

Reines Datenmodell ohne GTK-Bezug: Karten und Stapeltypen (Stock,
Waste, Foundation, TableauPile), die klassische Klondike-Ausgangs-
aufteilung und die Zugregeln (Ziehen, Ablegen, Aufdecken, Recycling).
Das UI in main.py liest ausschließlich diesen Zustand.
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

    def turn_face_up(self) -> None:
        """Deckt die Karte auf."""
        self.face_up = True

    def turn_face_down(self) -> None:
        """Dreht die Karte verdeckt."""
        self.face_up = False


class Deck:
    """Standard-Spiel mit 52 Karten; kann gemischt und ausgeteilt werden."""

    def __init__(self):
        self._cards = [Card(suit, rank) for suit in SUITS for rank in RANKS]

    def __len__(self) -> int:
        return len(self._cards)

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

    def take_last(self, n: int) -> list[Card]:
        """Nimmt die obersten n Karten (in Stapelreihenfolge) vom Stapel."""
        if n <= 0:
            return []
        if n > len(self._cards):
            raise ValueError("Nicht genug Karten im Stapel")
        taken = self._cards[-n:]
        del self._cards[-n:]
        return taken

    def clear(self) -> None:
        """Entfernt alle Karten vom Stapel."""
        self._cards.clear()


class Stock(Pile):
    """Nachziehstapel: verbleibende, verdeckte Karten."""


class Waste(Pile):
    """Ablagestapel: vom Stock gezogene Karten."""


class Foundation(Pile):
    """Zielstapel: Aufbau Ass → König."""


class TableauPile(Pile):
    """Spielsäule: Folge aus verdeckten und offenen Karten."""


# ---------------------------------------------------------------------------
# Spiel
# ---------------------------------------------------------------------------


class Game:
    """Kompletter Spielzustand: Stock, Waste, 4 Foundations, 7 Tableau."""

    FOUNDATION_COUNT = 4
    TABLEAU_COUNT = 7
    SUITS = SUITS
    RANKS = RANKS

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
            dealt[-1].turn_face_up()  # oberste Karte offen, Rest bleibt verdeckt
            pile.extend(dealt)

        # Rest des Decks liegt verdeckt als Nachziehstapel
        self.stock.extend(deck.deal_all())

    # ------------------------------------------------------------------
    # Spielmechanik (Klondike, Einzelkarten-Ziehen)
    # ------------------------------------------------------------------

    @classmethod
    def _rank_index(cls, card: Card) -> int:
        """Position des Kartenrangs in RANKS (Ass = 0 … König = 12)."""
        return cls.RANKS.index(card.rank)

    def draw_from_stock(self) -> None:
        """Klick auf den Nachziehstapel: Karte offen auf den Waste legen.

        Ist der Stock leer, wird der Waste verdeckt zurückgedreht
        (Recycling): Das Umkehren der Kartenliste sorgt dafür, dass im
        neuen Zyklus dieselbe Zugreihenfolge entsteht wie zuvor.
        """
        if not self.stock.is_empty():
            card = self.stock.take_top()
            card.turn_face_up()
            self.waste.add(card)
        elif not self.waste.is_empty():
            cards = list(self.waste)
            for card in cards:
                card.turn_face_down()
            self.stock.extend(reversed(cards))
            self.waste.clear()

    def take_sequence(self, pile: Pile, card: Card | None) -> list[Card]:
        """Kartenfolge, die ab `card` (inkl.) von `pile` gezogen werden darf.

        Leere Liste, wenn der Zug nicht erlaubt ist (verdeckte Karte,
        Nicht-Oberste bei Waste/Foundation, Nachziehstapel). Bei einer
        Tableau-Säule können mehrere offene Karten als Folge gezogen
        werden — sie muss absteigend und farbwechselnd sein.
        """
        if isinstance(pile, Stock) or pile.is_empty() or card is None:
            return []
        cards = list(pile)
        if isinstance(pile, (Waste, Foundation)):
            if card is not pile.top() or not card.face_up:
                return []
            return [card]
        # Tableau: Teilfolge ab `card` bis zur Oberste
        if card not in cards:
            return []
        tail = cards[cards.index(card):]
        if any(not c.face_up for c in tail):
            return []
        for lower, upper in zip(tail, tail[1:]):
            if not self._fits_on_tableau(lower, upper):
                return []
        return tail

    def can_drop(self, pile: Pile, cards: list[Card]) -> bool:
        """Regelprüfung: Darf die Kartenfolge auf `pile` abgelegt werden?

        Foundation: nur einzelne Karten, Ass startet, sonst gleiches
        Symbol mit nächsthöherem Rang. Tableau: auf leerer Säule nur
        König(e-Folge), sonst absteigend mit wechselnder Farbe. Auf
        Stock und Waste wird grundsätzlich nicht abgelegt.
        """
        if not cards or isinstance(pile, (Stock, Waste)):
            return False
        if isinstance(pile, Foundation):
            return self._foundation_accepts(pile, cards)
        return self._tableau_accepts(pile, cards)

    def _foundation_accepts(self, pile: Foundation, cards: list[Card]) -> bool:
        """Foundation-Regel: Einzelkarte, Ass startet, sonst gleicher Suit aufsteigend."""
        if len(cards) != 1:
            return False
        card = cards[0]
        if pile.is_empty():
            return card.rank == "A"
        top = pile.top()
        return (
            card.suit == top.suit
            and self._rank_index(card) == self._rank_index(top) + 1
        )

    def _tableau_accepts(self, pile: Pile, cards: list[Card]) -> bool:
        """Tableau-Regel: König startet auf leerer Säule, sonst absteigend farbwechselnd."""
        if pile.is_empty():
            return cards[0].rank == "K"
        return self._fits_on_tableau(pile.top(), cards[0])

    def _fits_on_tableau(self, lower: Card, upper: Card) -> bool:
        """Tableau-Schritt: `upper` um einen Rang niedriger als `lower`, Farbe wechselt."""
        return (
            upper.color != lower.color
            and self._rank_index(upper) == self._rank_index(lower) - 1
        )

    def remove_cards(self, pile: Pile, cards: list[Card]) -> bool:
        """Entfernt die oberste Kartenfolge `cards` aus `pile`.

        Die darunter liegende Karte bleibt zunächst verdeckt — die
        Aufdeckung passiert erst durch reveal_tableau_top, wenn die
        entnommenen Karten erfolgreich woanders abgelegt wurden.
        Fehlschlag, wenn `cards` nicht exakt am Stapelende liegt.
        """
        if list(pile)[-len(cards):] != list(cards):
            return False
        pile.take_last(len(cards))
        return True

    def reveal_tableau_top(self, pile: Pile) -> None:
        """Deckt die oberste Karte einer Tableau-Säule auf.

        Wird nach erfolgreichem Ablegen der gezogenen Karten aufgerufen;
        bei leeren Säulen, offener oberster Karte und Nicht-Tableau-
        Stapeln geschieht nichts.
        """
        if isinstance(pile, TableauPile) and not pile.is_empty():
            pile.top().turn_face_up()

    def drop_cards(self, pile: Pile, cards: list[Card]) -> bool:
        """Legt die Kartenfolge regelkonform auf `pile` ab."""
        if not self.can_drop(pile, cards):
            return False
        pile.extend(list(cards))
        return True

    def restore_cards(self, pile: Pile, cards: list[Card]) -> None:
        """Legt einen abgebrochenen Drag unverändert zurück auf `pile`."""
        pile.extend(list(cards))

    @property
    def is_won(self) -> bool:
        """Gewonnen, wenn alle 52 Karten auf den vier Foundations liegen."""
        return all(len(pile) == len(self.RANKS) for pile in self.foundations)
