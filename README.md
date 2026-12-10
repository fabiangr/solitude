<p align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.fabiangr.solitude.svg" width="112" height="112" alt="Solitude App-Icon">
</p>

# Solitude

Klassisches Klondike-Solitaire für den GNOME-Desktop — nativ mit GTK 4 und
libadwaita nach den GNOME Human Interface Guidelines.

**Spielen:** Karten per Drag & Drop verschieben oder per Doppelklick direkt
auf den passenden Zielstapel befördern. Neues Spiel mit `Strg+N`,
Einstellungen mit `Strg+Komma`. Fenstergröße, Kartenanimation und die
Rückfrage vor einem neuen Spiel werden dauerhaft gespeichert.

## Gestaltung

Das Erscheinungsbild folgt einem ruhigen „Bühne und Objekt“-Prinzip: Die
Fenster-Chrome bleibt libadwaita-Standard (HeaderBar, Menüs, Dialoge), das
Spielfeld ist eine eigene, abgerundete Fläche, und die Karten bleiben Papier.
Alle Farben, Radien und Linien stehen in `src/solitude/design.py` — eine
Quelle für Karten, Bühne und CSS.

Die Farben stammen aus dem frei zugänglichen Archiv von
[colorcombinations.org](https://colorcombinations.org/) (Sanzo Wadas
*Dictionary of Color Combinations*, 1933):

| Rolle | Palette | Farbe |
| --- | --- | --- |
| Bühne hell | [Celadon & Unbleached](https://colorcombinations.org/palettes/seiji-kinari/) | `#6B857A` Celadon, vertieft |
| Bühne dunkel | – | `#28362F` Pine |
| Karten | Celadon & Unbleached | `#F3EBDA` Unbleached |
| Herz und Karo | [Crimson & Navy](https://colorcombinations.org/palettes/kurenai-kon/) | `#9A2A2A` Crimson |
| Pik und Kreuz | Crimson & Navy | `#2B2B2B` Sumi |
| Akzent | [Pale Blue & Vermillion](https://colorcombinations.org/palettes/asagi-shu/) | `#D8453A` Vermillion |

Hell/Dunkel folgt dem System-Theme (`Adw.StyleManager`, live). Karten bleiben in
beiden Varianten Papier — nur Bühne, leere Plätze und Kartenrücken wechseln. Die
Kontraste sind per Test abgesichert (Suits ≥ 4.5:1, Karte zu Bühne ≥ 3:1 nach
WCAG 2.2), Karten und Plätze tragen übersetzte Beschriftungen für Screenreader.

Dasselbe Farbsystem trägt das App-Icon
(`data/icons/hicolor/scalable/apps/…svg`); die Vorschaukarte für GitHub liegt
in `data/branding/`.

## Installation & Start

### Voraussetzungen

Die Anwendung wurde unter Ubuntu/Debian und Fedora getestet:

**Ubuntu/Debian:**
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib-compile-schemas
```

**Fedora:**
```bash
sudo dnf install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib2-devel
```

### Direkt aus dem Checkout

```bash
source .venv/bin/activate   # falls vorhanden, sonst überspringen
python src/solitude/main.py
```

Alternativ als Modul (kanonischer Weg):

```bash
PYTHONPATH=src python -m solitude.main
```

### Installieren (Meson)

```bash
meson setup build --prefix=$HOME/.local
meson install -C build
# … danach steht `solitude` in $HOME/.local/bin bereit
```

### Flatpak

```bash
# Einmalig: Runtime und SDK (GNOME 51)
flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51

# Bauen und installieren (aus dem Projektverzeichnis)
flatpak-builder --user --install --force-clean flatpak-build io.github.fabiangr.solitude.yml

# Starten
flatpak run io.github.fabiangr.solitude
```

### Flatpak-Bundle

Jede Version liegt zusätzlich als Einzeldatei-Bundle auf der
GitHub-Release-Seite (`solitude-<version>.flatpak`):

```bash
flatpak install --user ./solitude-1.0.0.flatpak
flatpak run io.github.fabiangr.solitude
```

Ein Bundle hat keine automatischen Updates — für eine neue Version das neue
Bundle installieren.

## Sprachen (Internationalisierung)

Die Oberfläche ist mehrsprachig. **Quellsprache und Fallback ist Englisch**
(die gettext-`msgid`s); Deutsch liegt als Übersetzung vor. Die systemseitig
eingestellte Sprache wird automatisch berücksichtigt — für alle nicht
unterstützten Sprachen erscheint Englisch.

| Baustein | Ort |
| --- | --- |
| Laufzeit-Setup (Systemsprache binden) | `src/solitude/i18n.py` |
| Übersetzungen | `po/<sprache>.po` |
| Unterstützte Sprachen | `po/LINGUAS` |
| Quelldateien mit Texten | `po/POTFILES.in` |

**Neue Sprache ergänzen:** `cp po/de.po po/<sprache>.po`, `Language` und die
`msgstr`-Einträge anpassen, den Sprachcode in `po/LINGUAS` eintragen, neu
bauen. Beim Start aus dem Checkout kompiliert `i18n.py` die `.po`-Dateien per
`msgfmt` automatisch nach `.mo` (gettext-Tools vorausgesetzt); installiert
übernimmt Meson (`i18n.gettext`) die Kataloge nach `share/locale`.

## Tests

```bash
python tests/run_parallel.py                      # alle Testfälle parallel
meson test -C build                               # oder über Meson
.venv/bin/ruff check src tests                    # Lint
```

## Entstehung

Gebaut mit [Cline](https://cline.bot), [Deepseek](https://www.deepseek.com/en/news/deepseek-v4-1-flash/) und [GLM](https://z.ai/blog/glm-5.3-flash).

## Lizenz

Dieses Projekt ist unter der **GNU General Public License v3** lizenziert
(siehe [LICENSE](LICENSE)); das AppStream-Metainfo führt sie als
`GPL-3.0-only`.
