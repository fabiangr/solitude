#!/usr/bin/env python3
"""Cairo-gezeichnetes Karten-Widget für solitude.

Zeichnet einzelne Spielkarten in Poker-Proportionen: weiße Fläche mit
abgerundeten Ecken, Rang-Indizes oben links und um 180° gedreht unten
rechts, Suit-Symbole jeweils gegenüber in den freien Ecken (ebenfalls
gedreht), großes Suit-Symbol in der Bildmitte. Verdeckte Karten
erhalten einen Kartenrücken (dunkelrotes Feld mit Karo-Muster).
Leere Stapelplätze erscheinen als halbtransparente Slots mit
gestricheltem Rand und heben sich so von echten Karten ab.

Die Suit-Symbole sind font-unabhängige Cairo-Vektorpfade — die
Toy-Text-API von Cairo macht kein Font-Fallback, und Standardschriften
wie Noto Sans enthalten keine Kartensymbole (U+2660 ff.).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gtk  # noqa: E402  (gi.require_version geht voraus)
import cairo  # noqa: E402

try:
    from .board_layout import CARD_HEIGHT, CARD_WIDTH
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from board_layout import CARD_HEIGHT, CARD_WIDTH  # noqa: E402

if TYPE_CHECKING:
    from .game import Card


CORNER_RADIUS = 6

RED = (0.80, 0.05, 0.10)        # ♥ ♦
BLACK = (0.10, 0.10, 0.12)      # ♠ ♣
BORDER = (0.45, 0.45, 0.45)     # Kartenrand
BACK_FIELD = (0.55, 0.12, 0.16)  # Rückseiten-Feld
BACK_INSET = 6                  # Abstand Rückseiten-Feld vom Kartenrand
BACK_PATTERN_STEP = 8           # Diagonal-Abstand im Karo-Muster

# Leerer Stapelplatz (Slot): halbtransparente Fläche, gestrichelter Rand
SLOT_FILL = (0.20, 0.22, 0.26)  # dunkles Grau-Blau
SLOT_FILL_ALPHA = 0.16          # Deckkraft der Slot-Fläche
SLOT_BORDER = (0.35, 0.37, 0.40)
SLOT_BORDER_ALPHA = 0.85
SLOT_DASH = (4, 3)              # Strich-/Lückenlänge des Slot-Rands

# Eck-Indizes: Zahlenpositionen und Suit-Symbole in den freien Ecken
INDEX_FONT_SIZE = 14
INDEX_X = 7
INDEX_Y = 18           # Grundlinie des Rang-Texts
INDEX_CAP_HEIGHT = 10  # Ziffernhöhe (vertikale Ausrichtung des Symbols)
INDEX_SUIT_SIZE = 5    # halbe Kantenlänge des Eck-Symbols
CENTER_SUIT_SIZE = 12


class CardWidget(Gtk.DrawingArea):
    """Zeichnet eine einzelne Spielkarte (Vorder- oder Rückseite)."""

    def __init__(self, card: Card | None = None, face_up: bool = True):
        super().__init__()
        self.card = card
        self.face_up = face_up
        self._scale = 1.0

        self.set_content_width(CARD_WIDTH)
        self.set_content_height(CARD_HEIGHT)
        self.set_draw_func(self.on_draw)

    # ------------------------------------------------------------------
    # Skalierung
    # ------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        """Setzt den Anzeige-Maßstab (1.0 = Basisgröße 70x98 px).

        Das Widget beantragt die skalierte Größe; gezeichnet wird in
        Basisgeometrie und per Cairo-Transformation hochgerechnet,
        damit Vektorpfade und Linienbreiten mitskalieren.
        """
        self._scale = scale
        self.set_size_request(round(CARD_WIDTH * scale), round(CARD_HEIGHT * scale))
        self.queue_draw()

    @property
    def scale(self) -> float:
        """Aktueller Anzeige-Maßstab."""
        return self._scale

    # ------------------------------------------------------------------
    # Zeichnen
    # ------------------------------------------------------------------

    def on_draw(self, _area, cr, width, height, _user_data=None) -> None:
        """Draw-Funktion: zeichnet in Basisgeometrie, skaliert aufs Widget.

        Alle Koordinaten beziehen sich auf CARD_WIDTH x CARD_HEIGHT;
        der Cairo-Kontext wird auf die tatsächliche Widgetgröße
        hochskaliert, sodass Vektorpfade, Schriften und Linienbreiten
        mitskalieren.
        """
        if width <= 0 or height <= 0:
            return
        scale = min(width / CARD_WIDTH, height / CARD_HEIGHT)
        cr.save()
        cr.scale(scale, scale)

        # Kartenkörper bzw. leerer Stapelplatz, dann Vorder-/Rückseite
        self._rounded_rect(cr, 1, 1, CARD_WIDTH - 2, CARD_HEIGHT - 2, CORNER_RADIUS)
        if self.card is None:
            self._paint_slot(cr)
        else:
            self._paint_card(cr)
            if self.face_up:
                self._draw_front(cr, self.card)
            else:
                self._draw_back(cr)

        cr.restore()

    def _paint_card(self, cr) -> None:
        """Kartenkörper: weiße Fläche, abgerundete Ecken, feiner Rand."""
        cr.set_source_rgb(1, 1, 1)
        cr.fill_preserve()
        cr.set_source_rgb(*BORDER)
        cr.set_line_width(1.5)
        cr.stroke()

    def _paint_slot(self, cr) -> None:
        """Leerer Stapelplatz: halbtransparente Fläche, gestrichelter Rand.

        Hebt die Ablageplätze optisch von echten Karten ab: keine
        solide Kartenfläche, nur ein angedeuteter Zielbereich.
        """
        cr.set_source_rgba(*SLOT_FILL, SLOT_FILL_ALPHA)
        cr.fill_preserve()
        cr.set_source_rgba(*SLOT_BORDER, SLOT_BORDER_ALPHA)
        cr.set_line_width(1.5)
        cr.set_dash(SLOT_DASH)
        cr.stroke()

    def _draw_front(self, cr, card: Card) -> None:
        """Vorderseite: Eck-Indizes und großes Suit-Symbol.

        Die Rang-Zahlen sitzen oben links und unten rechts (um 180°
        gedreht); die Suit-Symbole jeweils gegenüber in den freien
        Ecken — unten ebenfalls gedreht.
        """
        color = RED if card.color == "red" else BLACK
        cr.set_source_rgb(*color)
        cr.select_font_face(
            "Sans", cairo.FontSlant.NORMAL, cairo.FontWeight.BOLD
        )
        cr.set_font_size(INDEX_FONT_SIZE)

        # Zahl oben links
        cr.save()
        cr.translate(INDEX_X, INDEX_Y)
        cr.show_text(card.rank)
        cr.restore()

        # Suit-Symbol oben rechts in der freien Ecke
        cr.save()
        self._draw_suit_symbol(
            cr,
            card.suit,
            INDEX_SUIT_SIZE,
            cx=CARD_WIDTH - INDEX_X - INDEX_SUIT_SIZE,
            cy=INDEX_Y - INDEX_CAP_HEIGHT / 2,
        )
        cr.restore()

        # Zahl unten rechts, um 180° gedreht
        cr.save()
        cr.translate(CARD_WIDTH - INDEX_X, CARD_HEIGHT - INDEX_Y)
        cr.rotate(math.pi)
        cr.show_text(card.rank)
        cr.restore()

        # Suit-Symbol unten links in der freien Ecke, um 180° gedreht
        cr.save()
        cr.translate(INDEX_X, CARD_HEIGHT - INDEX_Y)
        cr.rotate(math.pi)
        self._draw_suit_symbol(
            cr,
            card.suit,
            INDEX_SUIT_SIZE,
            cx=-INDEX_SUIT_SIZE,
            cy=-INDEX_CAP_HEIGHT / 2,
        )
        cr.restore()

        # Großes Suit-Symbol in der Bildmitte
        self._draw_suit_symbol(
            cr, card.suit, CENTER_SUIT_SIZE, CARD_WIDTH / 2, CARD_HEIGHT / 2
        )

    def _draw_back(self, cr) -> None:
        """Kartenrücken: dunkelrotes Innenfeld mit hellem Karo-Muster."""
        self._rounded_rect(
            cr, BACK_INSET, BACK_INSET,
            CARD_WIDTH - 2 * BACK_INSET, CARD_HEIGHT - 2 * BACK_INSET,
            CORNER_RADIUS - 2,
        )
        cr.set_source_rgb(*BACK_FIELD)
        cr.fill_preserve()
        cr.clip()
        cr.set_source_rgba(1, 1, 1, 0.22)
        cr.set_line_width(1)
        for i in range(-CARD_HEIGHT, CARD_WIDTH + CARD_HEIGHT, BACK_PATTERN_STEP):
            cr.move_to(i, 0)
            cr.line_to(i + CARD_HEIGHT, CARD_HEIGHT)
            cr.move_to(i, CARD_HEIGHT)
            cr.line_to(i + CARD_HEIGHT, 0)
        cr.stroke()

    # ------------------------------------------------------------------
    # Suit-Symbole als Vektorpfade (font-unabhängig)
    # ------------------------------------------------------------------

    def _draw_suit_symbol(
        self, cr, suit: str, size: float, cx: float = 0.0, cy: float = 0.0
    ) -> None:
        """Zeichnet ein Suit-Symbol mit halber Kantenlänge `size`, zentriert in (cx, cy).

        Alle Pfade sind in einer Einheitsbox (±1) definiert und werden
        ausschließlich per Transformation skaliert — font-unabhängig.
        """
        cr.save()
        cr.translate(cx, cy)
        cr.scale(size, size)
        if suit == "♥":
            self._heart_path(cr)
        elif suit == "♦":
            self._diamond_path(cr)
        elif suit == "♠":
            self._spade_path(cr)
        else:  # ♣
            self._club_path(cr)
        cr.fill()
        cr.restore()

    @staticmethod
    def _heart_path(cr) -> None:
        """♥ — Kuppen als Bézier-Bögen, Spitze unten (Einheitsbox ±1)."""
        cr.move_to(0.0, -0.5)
        cr.curve_to(-0.5, -1.0, -1.0, -0.55, -1.0, -0.2)
        cr.curve_to(-1.0, 0.35, -0.4, 0.55, 0.0, 1.0)
        cr.curve_to(0.4, 0.55, 1.0, 0.35, 1.0, -0.2)
        cr.curve_to(1.0, -0.55, 0.5, -1.0, 0.0, -0.5)
        cr.close_path()

    @staticmethod
    def _diamond_path(cr) -> None:
        """♦ — schlanke Raute (Einheitsbox ±1)."""
        cr.move_to(0.0, -1.0)
        cr.line_to(0.75, 0.0)
        cr.line_to(0.0, 1.0)
        cr.line_to(-0.75, 0.0)
        cr.close_path()

    @staticmethod
    def _spade_path(cr) -> None:
        """♠ — umgedrehtes, gestauchtes Herz plus geschwungenem Stiel."""
        cr.save()
        cr.rotate(math.pi)
        cr.scale(0.8, 0.75)
        CardWidget._heart_path(cr)
        cr.restore()
        cr.move_to(-0.30, 0.05)
        cr.curve_to(-0.30, 0.50, -0.10, 0.70, 0.0, 1.0)
        cr.curve_to(0.10, 0.70, 0.30, 0.50, 0.30, 0.05)
        cr.close_path()

    @staticmethod
    def _club_path(cr) -> None:
        """♣ — drei Kreise plus geschwungenem Stiel.

        Alle Teilpfade müssen in dieselbe Rotationsrichtung laufen:
        Nach der Nonzero-Winding-Fill-Rule hebt sich entgegengesetzter
        Umlaufsinn in Überlappungen auf und stanzt sie als weiße
        Lücken aus. Der Stiel läuft daher wie die arc()-Kreise im
        Uhrzeigersinn, beginnt mit verdeckter Oberkante im Kopfkreis
        (sonst bliebe dort eine weiße Querlinie) und füllt die Mitte
        zwischen den Seitenkreisen.
        """
        r = 0.42
        cr.new_sub_path()
        cr.arc(0.0, -0.46, r, 0, 2 * math.pi)      # Kopf
        cr.new_sub_path()
        cr.arc(-0.44, 0.14, r, 0, 2 * math.pi)     # links
        cr.new_sub_path()
        cr.arc(0.44, 0.14, r, 0, 2 * math.pi)      # rechts
        # Stiel: oben im Kopfkreis verankert (Oberkante dort verdeckt)
        cr.move_to(-0.26, -0.28)
        cr.line_to(0.26, -0.28)
        cr.curve_to(0.26, 0.46, 0.10, 0.70, 0.0, 1.0)
        cr.curve_to(-0.10, 0.70, -0.26, 0.46, -0.26, -0.28)
        cr.close_path()

    @staticmethod
    def _rounded_rect(cr, x, y, w, h, r) -> None:
        """Abgerundetes Rechteck als Cairo-Pfad."""
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)          # oben rechts
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)       # unten rechts
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)     # unten links
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)     # oben links
        cr.close_path()
