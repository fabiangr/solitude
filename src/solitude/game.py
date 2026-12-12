#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Spielmodell für Solitude: Karten, Stapel und Klondike-Regeln.

Reines Datenmodell ohne GTK-Bezug: Karten und Stapeltypen (Stock,
Waste, Foundation, TableauPile), die ihre Zugregeln selbst kennen —
polymorph über take_sequence_from/can_accept —, dazu die klassische
Klondike-Ausgangsaufteilung und die Zug-Orchestrierung in Game
(Ziehen, Ablegen, Aufdecken, Recycling). Das UI in main.py liest
ausschließlich diesen Zustand.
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
    def rank_index(self) -> int:
        """Position des Rangs in RANKS (Ass = 0 … König = 12)."""
        return RANKS.index(self.rank)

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

    # ------------------------------------------------------------------
    # Zugregeln (polymorph: jede Stapelart kennt ihre eigene)
    # ------------------------------------------------------------------

    def can_accept(self, cards: list[Card]) -> bool:
        """Regelprüfung: Darf die Folge auf diesen Stapel? (Basis: nein.)"""
        return False

    def accept(self, cards: list[Card]) -> bool:
        """Legt die Folge regelkonform ab; False, wenn unzulässig."""
        if not self.can_accept(cards):
            return False
        self.extend(list(cards))
        return True

    def take_sequence_from(self, card: Card | None) -> list[Card]:
        """Ziehbare Folge ab `card` (Basis: keine — z. B. verdeckter Stock)."""
        return []

    def reveal_top(self) -> None:
        """Deckt die oberste Karte auf, falls erforderlich (Basis: nichts zu tun)."""

    def remove_tail(self, cards: list[Card]) -> bool:
        """Entfernt `cards`, wenn sie exakt am Stapelende liegen; sonst False."""
        if not cards:
            return False  # leere Liste: nichts zu entfernen
        if list(self)[-len(cards):] != list(cards):
            return False
        self.take_last(len(cards))
        return True


class Stock(Pile):
    """Nachziehstapel: verbleibende, verdeckte Karten."""


class TopCardPile(Pile):
    """Stapel, aus dem nur die offene oberste Karte entnommen werden kann."""

    def take_sequence_from(self, card: Card | None) -> list[Card]:
        """Oberste offene Karte — oder keine, wenn `card` sie nicht ist."""
        if card is None or card is not self.top() or not card.face_up:
            return []
        return [card]


class Waste(TopCardPile):
    """Ablagestapel: vom Stock gezogene Karten."""


class Foundation(TopCardPile):
    """Zielstapel: Aufbau Ass → König."""

    def can_accept(self, cards: list[Card]) -> bool:
        """Foundation-Regel: Einzelkarte, Ass startet, sonst gleicher Suit aufsteigend."""
        if len(cards) != 1:
            return False
        card = cards[0]
        if self.is_empty():
            return card.rank == "A"
        top = self.top()
        return card.suit == top.suit and card.rank_index == top.rank_index + 1


class TableauPile(Pile):
    """Spielsäule: Folge aus verdeckten und offenen Karten."""

    def can_accept(self, cards: list[Card]) -> bool:
        """Tableau-Regel: König startet auf leerer Säule, sonst absteigend farbwechselnd."""
        if not cards:
            return False
        if self.is_empty():
            return cards[0].rank == "K"
        return self._fits_on(self.top(), cards[0])

    def take_sequence_from(self, card: Card | None) -> list[Card]:
        """Offene Folge ab `card` bis zur Oberste — nur wenn sie der Regel entspricht."""
        if card is None:
            return []
        cards = list(self)
        if card not in cards:
            return []
        tail = cards[cards.index(card):]
        if any(not c.face_up for c in tail):
            return []
        for lower, upper in zip(tail, tail[1:]):
            if not self._fits_on(lower, upper):
                return []
        return tail

    def reveal_top(self) -> None:
        """Deckt die oberste Karte auf (nichts zu tun bei leerer Säule)."""
        if not self.is_empty():
            self.top().turn_face_up()

    @staticmethod
    def _fits_on(lower: Card, upper: Card) -> bool:
        """Tableau-Schritt: `upper` um einen Rang niedriger als `lower`, Farbe wechselt."""
        return (
            upper.color != lower.color
            and upper.rank_index == lower.rank_index - 1
        )


# ---------------------------------------------------------------------------
# Spiel
# ---------------------------------------------------------------------------


class Game:
    """Kompletter Spielzustand: Stock, Waste, 4 Foundations, 7 Tableau.

    Die Methoden dieser Fassade sind das Vokabular der Spielmechanik
    (ziehen, aufnehmen, ablegen, aufdecken, zurücklegen): UI und Tests
    rufen ausschließlich sie auf — die Einzelregeln liegen in den
    Stapeltypen und bleiben hinter diesem Protokoll.
    """

    FOUNDATION_COUNT = 4
    TABLEAU_COUNT = 7
    SUITS = SUITS
    RANKS = RANKS

    def __init__(self, *, deal: bool = True):
        """Legt die Stapel an; `deal=False` startet mit leerem Brett (Tests)."""
        self.stock = Stock()
        self.waste = Waste()
        self.foundations: list[Foundation] = [
            Foundation() for _ in range(self.FOUNDATION_COUNT)
        ]
        self.tableau: list[TableauPile] = [
            TableauPile() for _ in range(self.TABLEAU_COUNT)
        ]
        if deal:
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

        Die Einzelregeln kennt der Stapel selbst: Stock gibt nichts her,
        Waste und Foundation nur die offene Oberste, das Tableau eine
        absteigende, farbwechselnde offene Folge.
        """
        return pile.take_sequence_from(card)

    def can_drop(self, pile: Pile, cards: list[Card]) -> bool:
        """Regelprüfung: Darf die Kartenfolge auf `pile` abgelegt werden?

        Die Einzelregeln kennt der Stapel selbst: Foundation nimmt
        einzeln aufsteigend, Tableau absteigend farbwechselnd, Stock
        und Waste grundsätzlich nichts.
        """
        return pile.can_accept(cards)

    def remove_cards(self, pile: Pile, cards: list[Card]) -> bool:
        """Entfernt die oberste Kartenfolge `cards` aus `pile`.

        Die darunter liegende Karte bleibt zunächst verdeckt — die
        Aufdeckung passiert erst durch reveal_tableau_top, wenn die
        entnommenen Karten erfolgreich woanders abgelegt wurden.
        Fehlschlag, wenn `cards` nicht exakt am Stapelende liegt.
        """
        return pile.remove_tail(cards)

    def reveal_tableau_top(self, pile: Pile) -> None:
        """Deckt die oberste Karte einer Tableau-Säule auf.

        Wird nach erfolgreichem Ablegen der gezogenen Karten aufgerufen;
        bei leeren Säulen, offener oberster Karte und Nicht-Tableau-
        Stapeln geschieht nichts.
        """
        pile.reveal_top()

    def drop_cards(self, pile: Pile, cards: list[Card]) -> bool:
        """Legt die Kartenfolge regelkonform auf `pile` ab."""
        return pile.accept(cards)

    def restore_cards(self, pile: Pile, cards: list[Card]) -> None:
        """Legt einen abgebrochenen Drag unverändert zurück auf `pile`."""
        pile.extend(list(cards))

    @property
    def is_won(self) -> bool:
        """Gewonnen, wenn alle 52 Karten auf den vier Foundations liegen."""
        return all(len(pile) == len(self.RANKS) for pile in self.foundations)
