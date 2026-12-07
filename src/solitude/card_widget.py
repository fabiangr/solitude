#!/usr/bin/env python3
"""Cairo-gezeichnetes Karten-Widget für Solitude.

Zeichnet einzelne Spielkarten in Poker-Proportionen: Papierfläche mit
abgerundeten Ecken, Rang oben links mit Suit-Symbol daneben auf
Ziffernhöhe, dieselbe Gruppe um 180° gedreht unten rechts, großes
Suit-Symbol ruhig in der Bildmitte. Verdeckte Karten erhalten einen
Kartenrücken aus einfarbigem Feld mit feiner Innenlinie — bewusst ohne
Muster. Leere Stapelplätze erscheinen als angedeutete, gestrichelte
Fläche und heben sich so von echten Karten ab.

Farben, Radien und Linienstärken kommen ausschließlich aus design.py;
das Widget kennt nur die Palette, die es bekommt (hell oder dunkel).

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
    from . import design
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from board_layout import CARD_HEIGHT, CARD_WIDTH  # noqa: E402
    import design  # noqa: E402

if TYPE_CHECKING:
    from .game import Card

# Eck-Indizes: Rang oben links, Suit-Symbol daneben auf Ziffernhöhe; unten
# rechts dieselbe Gruppe um 180° gedreht (klassische Kartenkonvention).
# Nebeneinander statt untereinander: Beim Übereinanderliegen bleibt nur
# der obere Streifen einer Karte sichtbar — darin müssen Rang UND Farbe
# ablesbar bleiben.
INDEX_FONT_SIZE = 15
INDEX_X = 7            # linker Rand des Rangs
INDEX_BASELINE = 19    # Grundlinie des Rangs
INDEX_SUIT_SIZE = 6    # halbe Kantenlänge des Eck-Symbols
INDEX_SUIT_GAP = 3     # Lücke zwischen Rang und Eck-Symbol
CENTER_SUIT_SIZE = 15  # halbe Kantenlänge des Mittelsymbols
CENTER_SUIT_ALPHA = 0.85

BACK_INSET = 5         # Abstand des Rückenfelds vom Kartenrand
BACK_LINE_INSET = 3    # Abstand der Innenlinie vom Feldrand

SLOT_BORDER_WIDTH = 1.5
SLOT_DASH = (5, 4)     # Strich-/Lückenlänge des Slot-Rands


class CardWidget(Gtk.DrawingArea):
    """Zeichnet eine einzelne Spielkarte (Vorder- oder Rückseite)."""

    def __init__(
        self,
        card: Card | None = None,
        face_up: bool = True,
        palette: design.Palette | None = None,
        label: str = "",
    ):
        super().__init__()
        self.card = card
        self.face_up = face_up
        self.palette = palette or design.LIGHT
        self.label = label
        self.highlight = False  # gültiges Ablageziel während eines Drags
        self._scale = 1.0

        self.set_content_width(CARD_WIDTH)
        self.set_content_height(CARD_HEIGHT)
        self.set_draw_func(self.on_draw)
        if label:
            # Sprachausgabe: Karte samt Lage ansagen („Herz Ass, Reihe 3“)
            self.update_property([Gtk.AccessibleProperty.LABEL], [label])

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

    def set_highlight(self, highlight: bool) -> None:
        """Markiert den Eintrag als gültiges Ablageziel (Akzentring)."""
        if highlight == self.highlight:
            return
        self.highlight = highlight
        self.queue_draw()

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
        self._rounded_rect(
            cr, 1, 1, CARD_WIDTH - 2, CARD_HEIGHT - 2, design.RADIUS_CARD
        )
        if self.card is None:
            self._paint_slot(cr)
        else:
            self._paint_card(cr)
            if self.face_up:
                self._draw_front(cr, self.card)
            else:
                self._draw_back(cr)
        if self.highlight:
            self._paint_highlight(cr)

        cr.restore()

    def _paint_highlight(self, cr) -> None:
        """Akzentring um das gültige Ablageziel — Rückmeldung beim Ziehen."""
        self._rounded_rect(
            cr, 1, 1, CARD_WIDTH - 2, CARD_HEIGHT - 2, design.RADIUS_CARD
        )
        cr.set_source_rgb(*self.palette.accent)
        cr.set_line_width(design.HIGHLIGHT_WIDTH)
        cr.set_dash([])  # durchgezogen, auch über einem gestrichelten Slot
        cr.stroke()

    def _paint_card(self, cr) -> None:
        """Kartenkörper: Papierfläche mit feiner, weicher Kontur."""
        palette = self.palette
        cr.set_source_rgb(*palette.card_face)
        cr.fill_preserve()
        cr.set_source_rgba(*palette.card_border, palette.card_border_alpha)
        cr.set_line_width(design.CARD_BORDER_WIDTH)
        cr.stroke()

    def _paint_slot(self, cr) -> None:
        """Leerer Stapelplatz: angedeutete Fläche, gestrichelter Rand.

        Hebt die Ablageplätze optisch von echten Karten ab: keine
        solide Kartenfläche, nur ein angedeuteter Zielbereich.
        """
        palette = self.palette
        cr.set_source_rgba(*palette.slot_fill, palette.slot_fill_alpha)
        cr.fill_preserve()
        cr.set_source_rgba(*palette.slot_border, palette.slot_border_alpha)
        cr.set_line_width(SLOT_BORDER_WIDTH)
        cr.set_dash(SLOT_DASH)
        cr.stroke()

    def _draw_front(self, cr, card: Card) -> None:
        """Vorderseite: Eck-Indizes (Rang mit Suit daneben) und Mittelsymbol.

        Die Gruppe aus Rang und Suit-Symbol sitzt oben links; dieselbe
        Gruppe noch einmal um 180° gedreht unten rechts — so ist die
        Karte aus beiden Blickrichtungen lesbar.
        """
        palette = self.palette
        color = palette.suit_red if card.color == "red" else palette.suit_black
        cr.set_source_rgb(*color)
        self._draw_corner_index(cr, card)
        cr.save()
        cr.translate(CARD_WIDTH, CARD_HEIGHT)
        cr.rotate(math.pi)
        self._draw_corner_index(cr, card)  # unten rechts, gedreht
        cr.restore()

        # Mittelsymbol: ruhiger Anker, leicht zurückgenommen
        cr.set_source_rgba(*color, CENTER_SUIT_ALPHA)
        self._draw_suit_symbol(
            cr, card.suit, CENTER_SUIT_SIZE, CARD_WIDTH / 2, CARD_HEIGHT / 2
        )

    def _draw_corner_index(self, cr, card: Card) -> None:
        """Eck-Gruppe: Rang mit Suit-Symbol daneben auf Ziffernhöhe.

        Das Symbol sitzt auf der Höhe der Ziffern, nicht darunter: Beim
        Übereinanderliegen bleibt nur der obere Streifen der Karte
        sichtbar — darin müssen Rang und Suit-Farbe beide ablesbar
        bleiben. Horizontale Ausrichtung folgt der Rangbreite („10“ ist
        breiter als „A“).
        """
        cr.select_font_face(
            "Sans", cairo.FontSlant.NORMAL, cairo.FontWeight.BOLD
        )
        cr.set_font_size(INDEX_FONT_SIZE)
        cr.move_to(INDEX_X, INDEX_BASELINE)
        cr.show_text(card.rank)
        ink = cr.text_extents(card.rank)
        # Tintenrechte-Kante statt x_advance: der Nachlaufraum der Glyphe
        # würde das Symbol sonst zu weit abrücken lassen.
        rank_right = INDEX_X + ink.x_bearing + ink.width
        self._draw_suit_symbol(
            cr,
            card.suit,
            INDEX_SUIT_SIZE,
            cx=rank_right + INDEX_SUIT_GAP + INDEX_SUIT_SIZE,
            cy=INDEX_BASELINE - ink.height / 2,
        )

    def _draw_back(self, cr) -> None:
        """Kartenrücken: einfarbiges Feld mit feiner Innenlinie.

        Bewusst ohne Muster: Der Rücken ist eine ruhige Fläche, die sich
        nur über Farbe und die Innenlinie von der Bühne abhebt.
        """
        palette = self.palette
        self._rounded_rect(
            cr, BACK_INSET, BACK_INSET,
            CARD_WIDTH - 2 * BACK_INSET, CARD_HEIGHT - 2 * BACK_INSET,
            design.RADIUS_CARD - 2,
        )
        cr.set_source_rgb(*palette.back_field)
        cr.fill()
        self._rounded_rect(
            cr, BACK_INSET + BACK_LINE_INSET, BACK_INSET + BACK_LINE_INSET,
            CARD_WIDTH - 2 * (BACK_INSET + BACK_LINE_INSET),
            CARD_HEIGHT - 2 * (BACK_INSET + BACK_LINE_INSET),
            design.RADIUS_CARD - 4,
        )
        cr.set_source_rgba(*palette.back_line, palette.back_line_alpha)
        cr.set_line_width(1)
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
