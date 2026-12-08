#!/usr/bin/env python3
"""Brett-Ansicht für Solitude: Karten-Widgets positionieren und befragen.

Das BoardView-Widget (ein Gtk.Fixed) besitzt die Karten-Einträge, den
Anzeige-Maßstab und die Schwebekarten eines Drags; es beantwortet
räumliche Fragen (Treffertest, Überlappungs-Ziel) und wendet den
Brett-Maßstab an. Die Spielregeln bleiben im Modell (game.py), die
Eingabe-Interpretation im Fenster (main.py) — Regeln fließen nur als
Prädikat hier ein, das Modell nur als Positionsquelle.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gdk, Gtk  # noqa: E402  (require_version geht voraus)

from .board_layout import (
    CARD_HEIGHT,
    CARD_SCALE,
    CARD_WIDTH,
    DESIGN_OFFSET_BUDGET,
    board_origin,
    iter_positions,
    offset_budget,
    position_of,
)
from .card_widget import CardWidget
from . import design
from .i18n import _

if TYPE_CHECKING:
    from .drag import DragState
    from .game import Card, Game, Pile

# Namen für Sprachausgabe (Screenreader). Jede Bezeichnung steht als
# literaler gettext-Aufruf (Quellsprache Englisch), damit xgettext sie für
# den Pot-Katalog findet; übersetzt wird erst beim Beschriften — so gilt zur
# Laufzeit die gebundene Sprache.

def _suit_name(suit: str) -> str:
    """Deckfarbe als übersetzter Name (♠/♥/♦/♣), sonst unverändert."""
    if suit == "♠":
        return _("Spades")
    if suit == "♥":
        return _("Hearts")
    if suit == "♦":
        return _("Diamonds")
    if suit == "♣":
        return _("Clubs")
    return suit


def _rank_name(rank: str) -> str:
    """Rang als übersetzter Name (A/K/Q/J/10), sonst unverändert."""
    if rank == "A":
        return _("Ace")
    if rank == "K":
        return _("King")
    if rank == "Q":
        return _("Queen")
    if rank == "J":
        return _("Jack")
    if rank == "10":
        return _("Ten")
    return rank

# Zeiger-Rückmeldung: Wo etwas passiert, zeigt der Cursor es an (HIG:
# Interaktives muss als interaktiv erkennbar sein). Ein Cursor je Name,
# geteilt von allen Karten.
_cursors: dict[str, Gdk.Cursor] = {}


def _cursor(name: str) -> Gdk.Cursor:
    """Benannter Zeiger aus dem System-Theme (gecacht)."""
    cursor = _cursors.get(name)
    if cursor is None:
        cursor = Gdk.Cursor.new_from_name(name, None)
        _cursors[name] = cursor
    return cursor


class BoardView(Gtk.Fixed):
    """Spielfeld: Karten fest positioniert (Gtk.Fixed), Maßstab und Treffer.

    Die Karten haben mit CARD_SCALE eine feste Größe und skalieren
    nicht mit dem Fenster; das Brett sitzt oben bündig und wird
    horizontal zentriert (board_origin). Die EXTERNAL-Richtlinie
    zeichnet niemals Scrollbalken — ab der Mindestfenstergröße passt
    das Brett stets vollständig in den sichtbaren Bereich. Die
    Säulen-Versätze richten sich nach dem sichtbaren Bereich
    (offset_budget): Jeder Resize berechnet Ursprung, Versätze und
    Basispositionen neu, ohne die Karten-Widgets zu verwerfen.
    """

    def __init__(self):
        super().__init__()
        self._game: Game | None = None  # Positionsquelle der Einträge
        # (CardWidget, Basis-X, Basis-Y, Stapel) — Positionen in Brett-Grundriss
        self._entries: list[tuple[CardWidget, int, float, Pile]] = []
        self._scale = CARD_SCALE  # fester Brett-Maßstab (fensterunabhängig)
        self._origin_x = 0  # Pixel-Ursprung des Bretts im Sichtfeld
        self._origin_y = 0  # (horizontal zentriert, oben bündig)
        # Offset-Budget der Säulen (Grundriss-Pixel); vor dem ersten
        # Layout-Pass gilt das Budget des Grundrisses
        self._budget = DESIGN_OFFSET_BUDGET
        self._palette = design.LIGHT  # Farben der Theme-Variante
        self._highlighted: Pile | None = None  # markiertes Ablageziel

    @property
    def palette(self) -> design.Palette:
        """Farbpalette, mit der die Karten gezeichnet werden."""
        return self._palette

    def set_palette(self, palette: design.Palette) -> None:
        """Wechselt die Palette (Theme-Wechsel) ohne Neuaufbau des Bretts."""
        self._palette = palette
        child = self.get_first_child()
        while child is not None:
            self._apply_palette(child, palette)
            child = child.get_next_sibling()

    def _apply_palette(self, widget: Gtk.Widget, palette: design.Palette) -> None:
        """Setzt die Palette auf einem Eintrag — auch in Schwebekarten."""
        if isinstance(widget, CardWidget):
            widget.palette = palette
            widget.queue_draw()
            return
        child = widget.get_first_child()
        while child is not None:
            self._apply_palette(child, palette)
            child = child.get_next_sibling()

    @property
    def scale(self) -> float:
        """Aktueller Brett-Maßstab (mit CARD_SCALE fest)."""
        return self._scale

    @property
    def origin(self) -> tuple[int, int]:
        """Pixel-Ursprung des Bretts im Sichtfeld (Zentrierung)."""
        return self._origin_x, self._origin_y

    def pixel_position(self, x: float, y: float) -> tuple[int, int]:
        """Grundriss-Position → Viewport-Pixel (Maßstab + Brett-Ursprung)."""
        return (round(x * self._scale) + self._origin_x,
                round(y * self._scale) + self._origin_y)

    @property
    def budget(self) -> float:
        """Aktuelles Offset-Budget der Säulen (Grundriss-Pixel)."""
        return self._budget

    @property
    def entries(self) -> list[tuple[CardWidget, int, float, Pile]]:
        """Karten-Einträge in Zeichnreihenfolge (Lesezugriff für Abfragen)."""
        return self._entries

    # ------------------------------------------------------------------
    # Aufbau und Skalierung
    # ------------------------------------------------------------------

    def rebuild(self, game: Game) -> None:
        """Baut das Brett anhand des Spielmodells vollständig neu auf."""
        self._game = game
        self._clear()
        self._highlighted = None  # neue Widgets: Markierung ist hinfällig
        for card, x, y, pile in iter_positions(game, self._budget):
            self._place(card, x, y, pile)

    def _clear(self) -> None:
        """Entfernt alle Karten-Widgets (GTK 4: Kinder manuell iterieren)."""
        child = self.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.remove(child)
            child = next_child
        self._entries.clear()

    def _place(self, card: Card | None, x: int, y: float, pile: Pile) -> None:
        """Setzt eine Karte (oder einen Leer-Platzhalter) für `pile` aufs Brett."""
        widget = CardWidget(
            card,
            face_up=card.face_up if card else True,
            palette=self._palette,
            label=self.entry_label(card, pile),
        )
        self.put(widget, x, y)
        cursor = self._cursor_for(card, pile)
        if cursor is not None:
            widget.set_cursor(cursor)
        self._entries.append((widget, x, y, pile))

    def _cursor_for(self, card: Card | None, pile: Pile) -> Gdk.Cursor | None:
        """Zeiger für einen Eintrag: Nachziehstapel klickbar, Karten greifbar.

        Karten sind nur greifbar, wenn sie offen liegen; verdeckte Karten und
        fremde Plätze behalten den Standardzeiger. Der Nachziehstapel ist auch
        als leerer Platz anklickbar (er dreht dann den Ablagestapel zurück).
        """
        if self._game is not None and pile is self._game.stock:
            return _cursor("pointer")
        if card is not None and card.face_up:
            return _cursor("grab")
        return None

    def entry_label(self, card: Card | None, pile: Pile) -> str:
        """Beschriftung eines Brett-Eintrags für Sprachausgabe.

        Karte und Ort getrennt („Herz Ass, Reihe 3“), damit Screenreader
        beides ansagen können. Verdeckte Karten nennen nur ihre Lage, nicht
        ihren Wert. Die Texte sind gettext-Msgids (englisch in der Quelle);
        benannte Platzhalter erlauben eine sprachgerechte Reihenfolge.
        """
        place = self._place_name(pile)
        if card is None:
            if place:
                return _("Empty slot, %(place)s") % {"place": place}
            return _("Empty slot")
        if not card.face_up:
            if place:
                return _("Hidden card, %(place)s") % {"place": place}
            return _("Hidden card")
        rank = _rank_name(card.rank)
        suit = _suit_name(card.suit)
        name = _("%(rank)s of %(suit)s") % {"rank": rank, "suit": suit}
        if place:
            return _("%(card)s, %(place)s") % {"card": name, "place": place}
        return name

    def _place_name(self, pile: Pile) -> str:
        """Name eines Stapels („Row 2“, „Foundation 4“, …) als Msgid."""
        game = self._game
        if game is None:
            return ""
        if pile is game.stock:
            return _("Draw pile")
        if pile is game.waste:
            return _("Discard pile")
        for index, foundation in enumerate(game.foundations):
            if pile is foundation:
                return _("Foundation %(number)d") % {"number": index + 1}
        for index, tableau in enumerate(game.tableau):
            if pile is tableau:
                return _("Row %(number)d") % {"number": index + 1}
        return ""

    def rescale(self, width: float, height: float, force: bool = False) -> None:
        """Berechnet Ursprung und Säulen-Versätze neu, wendet sie auf alle Karten an.

        Der Maßstab ist mit CARD_SCALE fest — die Kartengröße hängt
        nicht von der Fenstergröße ab. Stattdessen wird das Brett
        horizontal zentriert und oben bündig platziert (board_origin).
        Die Basis-
        positionen der Einträge werden anschließend aus dem Modell
        neu bestimmt (_reposition), denn die Säulen-Versätze hängen am
        offset_budget: Das Budget leitet sich aus dem sichtbar übrigen
        Platz unterhalb des Ursprungs ab — ein größeres Fenster
        entspannt gestauchte Säulen, ein kleineres staucht sie, ohne
        dass Karten über den Rand ragen.
        """
        if width <= 0 or height <= 0:
            return  # vor dem ersten echten Layout-Pass
        scale = CARD_SCALE
        origin_x, origin_y = board_origin(width, scale)
        budget = offset_budget(height - origin_y, scale)
        if (not force
                and (origin_x, origin_y) == (self._origin_x, self._origin_y)
                and abs(budget - self._budget) < 1e-3):
            return  # Layout unverändert
        self._scale = scale
        self._origin_x = origin_x
        self._origin_y = origin_y
        self._budget = budget
        # Mindestgröße = Sichtfeld: Der Viewport scrollt nur unterhalb
        # der Mindestgröße seines Kindes (dann nie) — das Brett füllt
        # den sichtbaren Bereich, der Koordinatenraum bleibt unverändert.
        self.set_size_request(round(width), round(height))
        if self._game is not None:
            self._reposition()
        for widget, x, y, _pile in self._entries:
            self.move(widget, *self.pixel_position(x, y))

    def _reposition(self) -> None:
        """Aktualisiert die Grundriss-Positionen der Einträge aus dem Modell.

        Die Widgets bleiben bestehen (kein Neuaufbau), nur ihre
        Basisposition wird neu bestimmt — die Versätze einer Säule
        hängen am aktuellen Budget. Karten, die das (neue) Modell nicht
        enthält — etwa schwebende Karten eines laufenden Gleitens —,
        behalten ihre bisherige Position bis zum nächsten rebuild().
        """
        positions: dict[Card, tuple[int, float]] = {}
        empty_slots: dict[Pile, tuple[int, float]] = {}
        for card, x, y, pile in iter_positions(self._game, self._budget):
            if card is None:
                empty_slots[pile] = (x, y)
            else:
                positions[card] = (x, y)
        for index, (widget, _x, _y, pile) in enumerate(self._entries):
            if widget.card is not None:
                new_pos = positions.get(widget.card)
            else:
                new_pos = empty_slots.get(pile)
            if new_pos is not None:
                self._entries[index] = (widget, new_pos[0], new_pos[1], pile)

    def set_highlight(self, target: Pile | None) -> None:
        """Markiert das oberste Blatt eines Stapels als Ablageziel.

        Rückmeldung während des Ziehens („Systemstatus sichtbar“): Nur ein
        Eintrag trägt den Akzentring, und nur solange sich das Ziel nicht
        ändert, wird neu gezeichnet.
        """
        if target is self._highlighted:
            return
        self._set_entry_highlight(self._highlighted, False)
        self._highlighted = target
        self._set_entry_highlight(target, True)

    def _set_entry_highlight(self, pile: Pile | None, highlight: bool) -> None:
        """Setzt den Akzentring auf dem obersten Eintrag von `pile`."""
        if pile is None:
            return
        entries = [entry for entry in self._entries if entry[3] is pile]
        if entries:
            entries[-1][0].set_highlight(highlight)

    # ------------------------------------------------------------------
    # Räumliche Abfragen
    # ------------------------------------------------------------------

    def card_position(self, card: Card) -> tuple[int, float] | None:
        """Grundriss-Position einer Karte im angezeigten Spielzustand."""
        if self._game is None:
            return None
        return position_of(self._game, self._budget, card)

    def entry_at(
            self, px: float, py: float
    ) -> tuple[CardWidget, int, float, Pile] | None:
        """Oberstes Karten-Widget am Punkt (skalierte Board-Koordinaten)."""
        for widget, x, y, pile in reversed(self._entries):
            wx, wy = self.pixel_position(x, y)
            if (wx <= px < wx + round(CARD_WIDTH * self._scale)
                    and wy <= py < wy + round(CARD_HEIGHT * self._scale)):
                return widget, x, y, pile
        return None

    def overlap_target(
            self,
            drag: DragState,
            accepts: Callable[[Pile, list[Card]], bool],
    ) -> Pile | None:
        """Stapel, den die schwebenden Karten am meisten überdecken.

        Maßgeblich ist die optische Überlappung: Das Rechteck der
        schwebenden Kartenfolge wird mit dem sichtbar obersten Blatt
        jedes Stapels verglichen. Gewählt wird unter den regelkonformen
        Zielen (`accepts`) der Stapel mit der größten Überlappungs-
        fläche — Karten landen so „magnetisch" auf dem Stapel, den sie
        überdecken, unabhängig von der genauen Cursor-Position.
        Der Quellstapel wird nie gewählt.
        """
        card_w = round(CARD_WIDTH * self._scale)
        card_h = round(CARD_HEIGHT * self._scale)
        gx, gy = drag.last_px, drag.last_py
        gw, gh = card_w, card_h
        if len(drag.cards) > 1:
            # Folgekarten ragen unterhalb des obersten Blatts heraus
            gh += round(
                (len(drag.cards) - 1) * drag.tail_offset * self._scale
            )

        # Sichtbar oberstes Blatt je Stapel: Die Einträge liegen in
        # Zeichnreihenfolge, also gewinnt der letzte Eintrag eines
        # Stapels. Der Quellstapel scheidet aus.
        top_positions: dict[Pile, tuple[int, int]] = {}
        for _widget, x, y, pile in self._entries:
            if pile is not drag.pile:
                top_positions[pile] = self.pixel_position(x, y)

        best_pile: Pile | None = None
        best_area = 0.0
        for pile, (wx, wy) in top_positions.items():
            if not accepts(pile, drag.cards):
                continue  # Stock/Waste und regelwidrige Ziele nie wählen
            overlap_w = min(gx + gw, wx + card_w) - max(gx, wx)
            overlap_h = min(gy + gh, wy + card_h) - max(gy, wy)
            if overlap_w <= 0 or overlap_h <= 0:
                continue
            area = overlap_w * overlap_h
            if area > best_area:
                best_area = area
                best_pile = pile
        return best_pile

    # ------------------------------------------------------------------
    # Schwebekarten (Drag)
    # ------------------------------------------------------------------

    def show_drag_ghost(
            self, cards: list[Card], px: int, py: int, tail_offset: float
    ) -> Gtk.Fixed:
        """Schwebende Kopie(n) der gezogenen Karten, über allem anderen."""
        ghost = Gtk.Fixed()
        for index, seq_card in enumerate(cards):
            layer = CardWidget(seq_card, face_up=True, palette=self._palette)
            ghost.put(layer, 0, round(index * tail_offset * self._scale))
        self.put(ghost, px, py)
        return ghost
