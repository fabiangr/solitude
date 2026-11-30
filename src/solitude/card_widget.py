#!/usr/bin/env python3
"""Cairo-gezeichnetes Karten-Widget für solitude (Iteration 2, 2026-11-30).

Zeichnet einzelne Spielkarten in Poker-Proportionen: weiße Fläche mit
abgerundeten Ecken, Eck-Indizes (Rang + Suit) oben links und um 180°
gedreht unten rechts, großes Suit-Symbol in der Bildmitte. Verdeckte
Karten erhalten einen Kartenrücken (dunkelrotes Feld mit Karo-Muster).

Die Suit-Symbole sind font-unabhängige Cairo-Vektorpfade — die
Toy-Text-API von Cairo macht kein Font-Fallback, und Standardschriften
wie Noto Sans enthalten keine Kartensymbole (U+2660 ff.).
"""

import math

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gtk
import cairo


# Poker-Standardproportionen (Verhältnis 5:7)
CARD_WIDTH = 70
CARD_HEIGHT = 98
CORNER_RADIUS = 6

RED = (0.80, 0.05, 0.10)        # ♥ ♦
BLACK = (0.10, 0.10, 0.12)      # ♠ ♣
BORDER = (0.45, 0.45, 0.45)     # Kartenrand
BACK_FIELD = (0.55, 0.12, 0.16)  # Rückseiten-Feld


class CardWidget(Gtk.DrawingArea):
    """Zeichnet eine einzelne Spielkarte (Vorder- oder Rückseite)."""

    def __init__(self, card=None, face_up: bool = True):
        super().__init__()
        self.card = card
        self.face_up = face_up

        self.set_content_width(CARD_WIDTH)
        self.set_content_height(CARD_HEIGHT)
        self.set_draw_func(self.on_draw)

    # ------------------------------------------------------------------
    # Zeichnen
    # ------------------------------------------------------------------

    def on_draw(self, area, cr, width, height, user_data=None):
        # Kartenkörper: weiße Fläche, abgerundete Ecken, feiner Rand
        self._rounded_rect(cr, 1, 1, width - 2, height - 2, CORNER_RADIUS)
        cr.set_source_rgb(1, 1, 1)
        cr.fill_preserve()
        cr.set_source_rgb(*BORDER)
        cr.set_line_width(1.5)
        cr.stroke()

        if self.card is None:
            return

        if self.face_up:
            self._draw_front(cr, width, height)
        else:
            self._draw_back(cr, width, height)

    def _draw_front(self, cr, width, height):
        color = RED if self.card.color == "red" else BLACK
        cr.set_source_rgb(*color)
        cr.select_font_face(
            "Sans", cairo.FontSlant.NORMAL, cairo.FontWeight.BOLD
        )

        # Index oben links: Rang-Text über Suit-Symbol
        cr.save()
        cr.translate(7, 18)
        cr.set_font_size(14)
        cr.show_text(self.card.rank)
        cr.translate(5, 13)
        self._draw_suit_symbol(cr, self.card.suit, 5.5)
        cr.restore()

        # Index unten rechts, um 180° gedreht
        cr.save()
        cr.translate(width - 7, height - 18)
        cr.rotate(math.pi)
        cr.set_font_size(14)
        cr.show_text(self.card.rank)
        cr.translate(5, 13)
        self._draw_suit_symbol(cr, self.card.suit, 5.5)
        cr.restore()

        # Großes Suit-Symbol in der Bildmitte
        self._draw_suit_symbol(cr, self.card.suit, 12, width / 2, height / 2)

    def _draw_back(self, cr, width, height):
        # Dunkelrotes Innenfeld mit hellem Karo-Muster
        inset = 6
        self._rounded_rect(
            cr, inset, inset, width - 2 * inset, height - 2 * inset,
            CORNER_RADIUS - 2,
        )
        cr.set_source_rgb(*BACK_FIELD)
        cr.fill_preserve()
        cr.clip()
        cr.set_source_rgba(1, 1, 1, 0.22)
        cr.set_line_width(1)
        step = 8
        for i in range(-height, width + height, step):
            cr.move_to(i, 0)
            cr.line_to(i + height, height)
            cr.move_to(i, height)
            cr.line_to(i + height, 0)
        cr.stroke()

    # ------------------------------------------------------------------
    # Suit-Symbole als Vektorpfade (font-unabhängig)
    # ------------------------------------------------------------------

    def _draw_suit_symbol(self, cr, suit, size, cx=0.0, cy=0.0):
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
    def _heart_path(cr):
        """♥ — Kuppen als Bézier-Bögen, Spitze unten (Einheitsbox ±1)."""
        cr.move_to(0.0, -0.5)
        cr.curve_to(-0.5, -1.0, -1.0, -0.55, -1.0, -0.2)
        cr.curve_to(-1.0, 0.35, -0.4, 0.55, 0.0, 1.0)
        cr.curve_to(0.4, 0.55, 1.0, 0.35, 1.0, -0.2)
        cr.curve_to(1.0, -0.55, 0.5, -1.0, 0.0, -0.5)
        cr.close_path()

    @staticmethod
    def _diamond_path(cr):
        """♦ — schlanke Raute (Einheitsbox ±1)."""
        cr.move_to(0.0, -1.0)
        cr.line_to(0.75, 0.0)
        cr.line_to(0.0, 1.0)
        cr.line_to(-0.75, 0.0)
        cr.close_path()

    def _spade_path(self, cr):
        """♠ — umgedrehtes, gestauchtes Herz plus geschwungenem Stiel."""
        cr.save()
        cr.rotate(math.pi)
        cr.scale(0.8, 0.75)
        self._heart_path(cr)
        cr.restore()
        cr.move_to(-0.30, 0.05)
        cr.curve_to(-0.30, 0.50, -0.10, 0.70, 0.0, 1.0)
        cr.curve_to(0.10, 0.70, 0.30, 0.50, 0.30, 0.05)
        cr.close_path()

    def _club_path(self, cr):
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
    def _rounded_rect(cr, x, y, w, h, r):
        """Abgerundetes Rechteck als Cairo-Pfad."""
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)          # oben rechts
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)       # unten rechts
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)     # unten links
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)     # oben links
        cr.close_path()