#!/usr/bin/env python3
"""Cairo-gezeichnetes Karten-Widget für solitude (Iteration 2, 2026-11-30).

Zeichnet einzelne Spielkarten in Poker-Proportionen: weiße Fläche mit
abgerundeten Ecken, Eck-Indizes (Rang + Suit) oben links und um 180°
gedreht unten rechts, großes Suit-Symbol in der Bildmitte. Verdeckte
Karten erhalten einen Kartenrücken (dunkelrotes Feld mit Karo-Muster).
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

        # Index oben links: Rang über Suit
        cr.set_font_size(14)
        cr.move_to(7, 18)
        cr.show_text(self.card.rank)
        cr.set_font_size(13)
        cr.move_to(7, 33)
        cr.show_text(self.card.suit)

        # Index unten rechts, um 180° gedreht
        cr.save()
        cr.translate(width - 7, height - 18)
        cr.rotate(math.pi)
        cr.set_font_size(14)
        cr.move_to(0, 0)
        cr.show_text(self.card.rank)
        cr.set_font_size(13)
        cr.move_to(0, 15)
        cr.show_text(self.card.suit)
        cr.restore()

        # Großes Suit-Symbol in der Bildmitte
        cr.set_font_size(30)
        extents = cr.text_extents(self.card.suit)
        cr.move_to(
            (width - extents.width) / 2 - extents.x_bearing,
            height / 2 - extents.y_bearing - extents.height / 2,
        )
        cr.show_text(self.card.suit)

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

    @staticmethod
    def _rounded_rect(cr, x, y, w, h, r):
        """Abgerundetes Rechteck als Cairo-Pfad."""
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)          # oben rechts
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)       # unten rechts
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)     # unten links
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)     # oben links
        cr.close_path()