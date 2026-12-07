#!/usr/bin/env python3
"""Design-System für Solitude: Farbpaletten, Radien und Kontrast-Helfer.

Eine Quelle für alle Farben der Anwendung. Die beiden Leitpaletten stammen
aus dem frei zugänglichen Archiv historischer Kombinationen von
colorcombinations.org (Sanzo Wadas *Dictionary of Color Combinations*,
1933):

* **Celadon & Unbleached** — https://colorcombinations.org/palettes/seiji-kinari/
  Ruhiges Seladongrün für das Spielfeld, ungebleichtes Papierweiß für die
  Karten, gedämpftes Salbeigrau für Linien.
* **Pale Blue & Vermillion** — https://colorcombinations.org/palettes/asagi-shu/
  浅葱-Blau für den Kartenrücken im dunklen Theme, Zinnoberrot als Akzent
  für Interaktions-Rückmeldung.
* **Crimson & Navy** — https://colorcombinations.org/palettes/kurenai-kon/
  紅 (Crimson) für Herz und Karo, Sumi-Schwarz für Pik und Kreuz.

Die Aufteilung folgt der HIG-Idee „Bühne und Objekt“: Die Fenster-Chrome
bleibt beim libadwaita-Standard (HeaderBar, Menüs, Dialoge), das Spielfeld
wird zur ruhigen Bühne, die Karten bleiben die Objekte mit den höchsten
Kontrasten. Karten sind in beiden Themes Papier — nur Bühne und leere
Plätze wechseln mit dem System-Theme, damit Zinnober und Sumi auf Papier
immer denselben (messbaren) Kontrast behalten.

Das Modul ist bewusst GTK-frei: Paletten werden als reine Werte geliefert,
die Theme-Wahl entscheidet der Aufrufer (Adw.StyleManager in main.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from string import Template

# ---------------------------------------------------------------------------
# Rohfarben der Leitpaletten (Hex, wie auf colorcombinations.org)
# ---------------------------------------------------------------------------

CELADON = "#8DB6A5"        # 青磁 — Bühne (Spielfeld) im hellen Theme
CELADON_DEEP = "#6B857A"   # 青磁, ins Dunkle gezogen — Figur/Grund zur Papierkarte
UNBLEACHED = "#F3EBDA"     # 生成 — Papierweiß der Karten
SAGE = "#6E7B6A"           # gedämpftes Salbeigrau für Linien und leere Plätze

ASAGI = "#6B9BB0"          # 浅葱 — Kartenrücken im dunklen Theme
VERMILLION = "#D8453A"     # 朱 — Akzent für Interaktions-Rückmeldung
CRIMSON = "#9A2A2A"        # 紅 — Herz und Karo (Palette „Crimson & Navy“)
SUMI = "#2B2B2B"           # 墨 — Pik und Kreuz

# Dunkle Bühne: eigenständiger Ton aus CELADON + SUMI — die Palette liefert
# keine dunkle Variante, deshalb hier als abgedunkelte Mischung notiert.
PINE = "#28362F"           # 松葉 — Bühne im dunklen Theme und Kartenrücken hell

# ---------------------------------------------------------------------------
# Geometrie-Tokens (sprachliche Einheit mit dem HIG-Raster)
# ---------------------------------------------------------------------------

RADIUS_CARD = 7      # Eckenradius der Karten und leerer Plätze (Basisgeometrie)
RADIUS_BOARD = 14    # Eckenradius der Spielfeld-Fläche (CSS-Pixel)

CARD_BORDER_WIDTH = 1.0  # Kontur der Karte in Basisgeometrie
HIGHLIGHT_WIDTH = 2.0    # Ring um das gültige Ablageziel beim Ziehen

# ---------------------------------------------------------------------------
# Farbwerte
# ---------------------------------------------------------------------------

Color = tuple[float, float, float]


def rgb(hex_color: str) -> Color:
    """Hex-Farbe (#RRGGBB) als Cairo-taugliches RGB-Tripel (0..1)."""
    value = hex_color.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Keine #RRGGBB-Farbe: {hex_color!r}")
    channels = tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return channels  # type: ignore[return-value]


def relative_luminance(color: Color) -> float:
    """Relative Helligkeit nach WCAG 2.2 (0 = schwarz, 1 = weiß)."""

    def channel(value: float) -> float:
        if value <= 0.03928:
            return value / 12.92
        return ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(value) for value in color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(first: Color, second: Color) -> float:
    """Kontrastverhältnis zweier Farben nach WCAG 2.2 (1:1 … 21:1)."""
    brighter, darker = sorted(
        (relative_luminance(first), relative_luminance(second)), reverse=True
    )
    return (brighter + 0.05) / (darker + 0.05)


@dataclass(frozen=True)
class Palette:
    """Alle Flächen und Linien einer Theme-Variante.

    Die Felder halten Hex-Werte (#RRGGBB) — eine Repräsentation für
    Palette und CSS; die RGB-Tripel fürs Zeichnen leiten die
    Properties aus den Hex-Werten ab. Deckkräfte stehen als eigene
    Felder daneben, weil sie beim Zeichnen getrennt gesetzt werden
    (set_source_rgba).
    """

    board: str
    board_line: str
    board_line_alpha: float
    slot_fill: str
    slot_fill_alpha: float
    slot_border: str
    slot_border_alpha: float
    card_face: str
    card_border: str
    card_border_alpha: float
    back_field: str
    back_line: str
    back_line_alpha: float
    suit_red: str
    suit_black: str
    accent: str

    # RGB-Tripel fürs Zeichnen (abgeleitet, nicht eigenständig gepflegt)
    @property
    def board_rgb(self) -> Color:
        return rgb(self.board)

    @property
    def board_line_rgb(self) -> Color:
        return rgb(self.board_line)

    @property
    def slot_fill_rgb(self) -> Color:
        return rgb(self.slot_fill)

    @property
    def slot_border_rgb(self) -> Color:
        return rgb(self.slot_border)

    @property
    def card_face_rgb(self) -> Color:
        return rgb(self.card_face)

    @property
    def card_border_rgb(self) -> Color:
        return rgb(self.card_border)

    @property
    def back_field_rgb(self) -> Color:
        return rgb(self.back_field)

    @property
    def back_line_rgb(self) -> Color:
        return rgb(self.back_line)

    @property
    def suit_red_rgb(self) -> Color:
        return rgb(self.suit_red)

    @property
    def suit_black_rgb(self) -> Color:
        return rgb(self.suit_black)

    @property
    def accent_rgb(self) -> Color:
        return rgb(self.accent)


LIGHT = Palette(
    board=CELADON_DEEP,
    board_line=SAGE,
    board_line_alpha=0.22,
    slot_fill=SAGE,
    slot_fill_alpha=0.30,
    slot_border=UNBLEACHED,
    slot_border_alpha=0.45,
    card_face=UNBLEACHED,
    card_border=SUMI,
    card_border_alpha=0.18,
    back_field=PINE,
    back_line=UNBLEACHED,
    back_line_alpha=0.28,
    suit_red=CRIMSON,
    suit_black=SUMI,
    accent=VERMILLION,
)

DARK = Palette(
    board=PINE,
    board_line=CELADON,
    board_line_alpha=0.16,
    slot_fill=UNBLEACHED,
    slot_fill_alpha=0.10,
    slot_border=UNBLEACHED,
    slot_border_alpha=0.34,
    # Karten bleiben Papier: Crimson und Sumi behalten ihren Kontrast
    card_face=UNBLEACHED,
    card_border=SUMI,
    card_border_alpha=0.28,
    back_field=ASAGI,
    back_line=UNBLEACHED,
    back_line_alpha=0.34,
    suit_red=CRIMSON,
    suit_black=SUMI,
    accent=VERMILLION,
)


def palette_for_dark(dark: bool) -> Palette:
    """Palette der Theme-Variante (hell/dunkel)."""
    return DARK if dark else LIGHT


# ---------------------------------------------------------------------------
# CSS für die Spielfeld-Fläche (Fenster-Chrome bleibt libadwaita-Standard)
# ---------------------------------------------------------------------------

# Die Spielfeld-Fläche ist die einzige eigene Fläche: abgerundet, ruhig,
# ohne Schatten. Der Innenring fasst die Bühne, ohne sie zu betonen.
# Platzhalter als string.Template, damit die CSS-Braces unangetastet bleiben.
BOARD_CSS = """
.board-frame {
  border-radius: ${radius}px;
  background-color: ${board};
  box-shadow: inset 0 0 0 1px alpha(${line}, ${line_alpha});
}
.board-frame scrolledwindow,
.board-frame scrolledwindow > viewport,
.board-frame scrolledwindow undershoot {
  background: none;
  box-shadow: none;
  border: none;
}
"""


def board_css(dark: bool) -> str:
    """CSS der Spielfeld-Fläche für die Theme-Variante."""
    palette = palette_for_dark(dark)
    return Template(BOARD_CSS).substitute(
        radius=RADIUS_BOARD,
        board=palette.board,
        line=palette.card_face,
        line_alpha=palette.board_line_alpha,
    )
