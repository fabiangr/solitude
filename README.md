<p align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.fabiangr.solitude.svg" width="112" height="112" alt="Solitude App-Icon">
</p>

# Solitude

Klassisches Klondike-Solitaire für den GNOME-Desktop — nativ mit GTK 4 und libadwaita.

[![Platform: Linux](https://img.shields.io/badge/platform-Linux-informational)](https://github.com/fabiangr/solitude)
[![UI: GTK 4 + libadwaita](https://img.shields.io/badge/UI-GTK%204%20%2B%20libadwaita-blueviolet)](https://www.gnome.org/)
[![Runtime: Python 3.12+](https://img.shields.io/badge/runtime-Python%203.12%2B-3776ab)](https://www.python.org/)
[![Paket: Flatpak](https://img.shields.io/badge/paket-Flatpak-4a90d9)](https://flatpak.org/)
[![Release: v1.0.1](https://img.shields.io/badge/release-v1.0.1-success)](https://github.com/fabiangr/solitude/releases)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-green.svg)](LICENSE)

**Repository:** https://github.com/fabiangr/solitude

Ein vollständiges Klondike: 52 Karten, sieben Spielsäulen, vier Zielstapel und ein
Nachziehstapel mit Recycling. Gespielt wird mit Maus oder Touchpad — die Oberfläche
bleibt dabei ruhig und nah an GNOME.

- **Nativ:** GTK 4 und libadwaita mit HIG-konformer Kopfzeile, Dialogen und
  Tastenkürzeln; Hell/Dunkel folgt live dem System.
- **Direkt:** Kartenfolgen per Drag & Drop, Doppelklick auf den Zielstapel, weiches
  Gleiten ans Ziel (abschaltbar).
- **Ruhig:** Karten behalten immer dieselbe Größe; lange Säulen stauchen zuerst die
  verdeckten Karten, nie die offenen.
- **Persistent:** Fenstergröße, Animation und Rückfrage vor einem neuen Spiel liegen
  in GSettings.
- **Sandbox-freundlich:** Flatpak ohne Netzwerk- und Dateisystemzugriff — nur Wayland,
  IPC und GPU.
- **Übersetzt:** Englisch ist die Quellsprache, Deutsch liegt als gettext-Katalog bei.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="data/branding/screenshot-dark.png">
    <img src="data/branding/screenshot-light.png" width="800"
         alt="Solitude: Klondike-Spielbrett mit Karten, Zielstapeln und Ablagestapel">
  </picture>
</p>

## Inhalt

- [Was ist das?](#was-ist-das)
- [Funktionen](#funktionen)
- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
- [Schnellstart](#schnellstart)
- [Spielablauf und Bedienung](#spielablauf-und-bedienung)
- [Einstellungen](#einstellungen)
- [Design](#design)
- [Projektstruktur](#projektstruktur)
- [Entwicklung](#entwicklung)
- [Fehlerbehebung](#fehlerbehebung)
- [Mitmachen](#mitmachen)
- [Lizenz](#lizenz)

## Was ist das?

[Klondike](https://de.wikipedia.org/wiki/Klondike_(Patience)) ist die Patience, die
die meisten unter „Solitaire“ kennen: Man legt die 52 Karten in absteigenden,
farbwechselnden Folgen auf sieben Spielsäulen ab und baut die vier Zielstapel je
Farbe von Ass bis König auf.

Solitude ist eine vollständige Umsetzung für den GNOME-Desktop — kein Karten-Toolkit
und kein Browser-Spiel, sondern eine native Anwendung: Spielregeln, Brett-Geometrie
und Farben sind getrennte, testbare Module; die Oberfläche ist GTK 4 mit
libadwaita-Chrome. Verteilung erfolgt als Flatpak-Bundle über die
[GitHub-Releases](https://github.com/fabiangr/solitude/releases).

## Funktionen

| Bereich | Was es kann |
|---|---|
| Ziehen und Ablegen | Ganze offene Folgen per Drag & Drop; während des Ziehens markiert ein Akzentring das gültige Ziel, abgelegt wird auf dem regelkonformen Ziel mit der größten optischen Überlappung |
| Doppelklick | Befördert die oberste offene Karte von den Spielsäulen oder vom Ablagestapel direkt auf den passenden Zielstapel |
| Nachziehstapel | Klick zieht eine Karte; ein leerer Stapel dreht den Ablagestapel verdeckt zurück |
| Gewinn | Alle 52 Karten auf den Zielstapeln → Gewinn-Dialog mit „Neues Spiel“ |
| Layout | Feste Kartengröße (≈94 × 132 px), Brett oben bündig und horizontal zentriert; lange Säulen stauchen zuerst verdeckte Karten |
| Darstellung | Papierkarten in beiden Themes, ruhige Bühne, leere Plätze als gestrichelte Fläche; System-Theme wird live nachgezogen |
| Bedienung | Kopfzeile mit Primäraktion, Primär-Menü, Tastenkürzel; Drag & Drop mit Maus oder Touchpad |
| Barrierefreiheit | Karten, Slots und Stapel tragen beschriftete Accessible-Namen; offene Karten zeigen den Greif-Zeiger |
| Sprache | Quellsprache Englisch, deutscher gettext-Katalog im Bundle |
| Verteilung | Meson-Installation oder Flatpak-Bundle mit minimalen Rechten (kein Netz, kein Dateisystem) |

## Voraussetzungen

Linux mit GTK 4 und libadwaita; entwickelt und getestet unter Fedora und
Ubuntu/Debian. Das Flatpak bringt seine Laufzeit selbst mit.

| Werkzeug | Wofür | Hinweis |
|---|---|---|
| Python ≥ 3.12 | Anwendung | mit PyGObject und pycairo |
| GTK 4 + libadwaita ≥ 1.4 | Oberfläche | Systempakete |
| Meson ≥ 1.0 | Installation | plus Ninja |
| gettext | Übersetzungen | `msgfmt` für die Kataloge |
| Flatpak (optional) | Bundle | Runtime `org.gnome.Platform//51` |

**Fedora**

```bash
sudo dnf install python3-gobject python3-cairo gtk4 libadwaita meson gettext
```

**Ubuntu/Debian**

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 \
    libglib2.0-bin meson ninja-build gettext
```

## Installation

### Flatpak-Bundle

Jede Version liegt als Einzeldatei auf der
[Release-Seite](https://github.com/fabiangr/solitude/releases)
(`solitude-<version>.flatpak`). Bundles haben keine automatischen Updates — für eine
neue Version das neue Bundle installieren.

```bash
flatpak install --user ./solitude-1.0.1.flatpak
flatpak run io.github.fabiangr.solitude
```

### Flatpak aus dem Checkout

```bash
flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51   # einmalig
flatpak-builder --user --install --force-clean flatpak-build io.github.fabiangr.solitude.yml
flatpak run io.github.fabiangr.solitude
```

### Meson

```bash
meson setup build --prefix="$HOME/.local"
meson install -C build     # `solitude` liegt danach in `$HOME/.local/bin`
```

### Aus dem Checkout

```bash
PYTHONPATH=src python -m solitude.main   # kanonischer Start
```

Schema und App-Icon werden beim Checkout-Start aus `data/` bereitgestellt — eine
Installation ist dafür nicht nötig.

## Schnellstart

```bash
just run      # App aus dem Checkout starten
just check    # Lint und alle Testfälle
just flatpak  # Flatpak bauen und lokal installieren
just --list   # alle Rezepte
```

## Spielablauf und Bedienung

Ziel ist, alle vier Zielstapel von Ass bis König aufzubauen. Auf den Spielsäulen
liegen Karten absteigend und farbwechselnd; auf eine leere Säule darf nur ein
König. Der Nachziehstapel gibt eine Karte pro Klick, ein leerer Stapel wird
zurückgedreht.

| Aktion | Bedienung |
|---|---|
| Offene Karte oder ganze offene Folge verschieben | Ziehen und fallen lassen |
| Karte auf einen Zielstapel befördern | Doppelklick auf die Karte |
| Karte nachziehen | Klick auf den Nachziehstapel |
| Neues Spiel | Button „Neues Spiel“, `Strg+N` oder Menü |
| Einstellungen | `Strg+Komma` oder Menü |
| Info-Dialog | Primär-Menü → „Info“ |

Ein abgebrochener oder regelwidriger Zug springt an seinen Platz zurück; Karten
gleiten dabei sanft ans Ziel, solange die Animation aktiviert ist.

## Einstellungen

Die Präferenzen liegen im GSettings-Schema `io.github.fabiangr.solitude` und gelten
sofort.

| Schlüssel | Default | Wirkung |
|---|---|---|
| `animate-moves` | `true` | Karten gleiten ans Ziel statt zu springen (konstante Geschwindigkeit, abschaltbar) |
| `confirm-new-game` | `true` | Rückfrage, bevor ein laufendes Spiel verworfen wird |
| `window-size` | `(800, 600)` | zuletzt verwendete Fenstergröße, beim Schließen gespeichert |

Die Mindestgröße des Fensters ist 800 × 600; darunter bleibt das Brett nicht mehr
vollständig bedienbar.

## Design

- **Palette:** „Celadon & Unbleached“, „Crimson & Navy“ und „Pale Blue & Vermillion“
  aus Sanzo Wadas *Dictionary of Color Combinations* — Celadon als Bühne, Papier für
  die Karten, Crimson als Akzent. Alle Farben stehen in `design.py`; die Widgets
  zeichnen ausschließlich mit der übergebenen Palette.
- **Papier bleibt Papier:** Karten sind in beiden Themes hell; nur Bühne, leere Plätze
  und Kartenrücken wechseln mit dem Theme.
- **Feste Größe:** Die Karten skalieren nicht mit dem Fenster. Zusätzliche
  Fensterhöhe kommt den Säulen-Versätzen zugute, nicht der Kartengröße.
- **Kontrast per Test:** Suit-Farben ≥ 4,5:1, Karte zu Bühne und Rücken zu Bühne
  ≥ 3:1 — geprüft in `tests/theme.py`.
- **Zeichnung:** Karten, Suit-Symbole und Slots entstehen mit Cairo als Vektorpfade;
  keine Font-Abhängigkeit für die Symbole.

## Projektstruktur

```
src/solitude/
  main.py           Anwendung, Fenster, Dialoge, Aktionen
  game.py           Klondike-Regeln und Spielzustand (GTK-frei)
  board_layout.py   Brett-Geometrie, Kartengröße (GTK-frei)
  board_view.py     Brett-Widget: Positionen, Slots, Schwebekarten
  card_widget.py    Karten- und Slot-Zeichnung (Cairo)
  drag.py           Gesten, Doppelklick, Ablegen, Gleiten
  glide.py          Gleit-Animation (GLib-Zeitgeber)
  design.py         Palette, Radien, CSS (GTK-frei)
  settings.py       GSettings und Entwickler-Fallback
  i18n.py           gettext-Anbindung
  app_info.py       App-Identität (eine Quelle)
  dev_checkout.py   Erkennung des Checkout-Starts
data/               Icon, Desktop-Eintrag, Schema, AppStream-Metainfo
data/branding/      Screenshots und Social Preview
po/                 Übersetzungen (de)
tests/              Testfälle, thematisch gebündelt
justfile            Entwicklungsaufgaben
meson.build         Build und Installation
io.github.fabiangr.solitude.yml   Flatpak-Manifest
.github/workflows/  Release-Workflow (Tag v* → Flatpak-Bundle)
```

```
Gtk.Application (main.py)
└── MainWindow ── HeaderBar · BoardView · Dialoge
     ├── drag.py          Gesten, Doppelklick, Ablegen, Gleiten
     ├── game.py          Klondike-Regeln, GTK-frei
     ├── board_layout.py  Geometrie, GTK-frei
     ├── design.py        Palette, Radien, CSS
     └── settings.py      GSettings
```

## Entwicklung

```bash
just           # Übersicht aller Rezepte
just run       # App aus dem Checkout starten
just check     # Lint + alle Testfälle
just test 2    # Testfälle parallel mit zwei Workern
just bundle    # Release-Bundle solitude-<version>.flatpak bauen
```

| Rezept | Wirkung |
|---|---|
| `just run` | App aus dem Checkout starten |
| `just setup` / `build` / `install` | Meson-Build-Verzeichnis, kompilieren, nach `PREFIX` installieren (Default `$HOME/.local`) |
| `just test [jobs]` | alle Testfälle parallel (Standard: bis zu vier Worker) |
| `just lint` | ruff über `src` und `tests` |
| `just check` | Lint und Tests nacheinander |
| `just test-meson` | Testsuite über Meson (inklusive Lint-Test) |
| `just pot` | gettext-Vorlage `po/solitude.pot` neu erzeugen |
| `just version` | App-Version aus `app_info.py` |
| `just flatpak` / `flatpak-run` | Flatpak bauen, installieren und starten |
| `just bundle` / `clean` / `distclean` | Release-Bundle, Build aufräumen, Build-Verzeichnis löschen |

Die Testfälle liegen thematisch gebündelt in `tests/` (z. B. `drag_and_drop.py`,
`pile_drop_rules.py`, `theme.py`); jede Testmethode heißt
`should_<erwartetes Verhalten>`. Neue Dateien werden vom Runner automatisch erkannt.
UI-Tests überspringen sich, wenn keine Anzeige verfügbar ist.

```bash
python tests/run_parallel.py   # alle Testfälle parallel
meson test -C build            # oder über Meson
.venv/bin/ruff check src tests # Lint
```

Der Release-Workflow `.github/workflows/release.yml` läuft bei einem Tag `v*`:
Er prüft Metainfo und Desktop-Eintrag, baut im GNOME-SDK das Flatpak-Bundle und hängt
`solitude-<version>.flatpak` an das GitHub-Release.

Renovate läuft über `.github/workflows/renovate.yml` montags um 02:00 UTC oder manuell
per `workflow_dispatch`; `.github/renovate-global.json` beschränkt den Lauf explizit auf
dieses Repository. Dafür muss in den Repository-Secrets `RENOVATE_TOKEN` gesetzt sein:
ein auf dieses Repository beschränktes Fine-grained Personal Access Token mit
Schreibrechten für Contents, Issues, Pull requests und Workflows. Der Workflows-Zugriff
ist nötig, damit Renovate auch GitHub-Actions in Workflow-Dateien aktualisieren kann.

## Fehlerbehebung

| Symptom | Ursache und Lösung |
|---|---|
| Einstellungen sind im Checkout deaktiviert (Schalter grau) | `glib-compile-schemas` fehlt; das Paket `glib2` (Fedora) bzw. `libglib2.0-bin` (Debian/Ubuntu) installieren |
| Info-Dialog zeigt ein altes Icon | Eine ältere Installation liegt im Icon-Suchpfad; App neu bauen/installieren oder aus dem Checkout starten (der Checkout-Pfad hat Vorrang) |
| Flatpak-Oberfläche bleibt englisch | Bundle vor v1.0.1 oder ohne eingebettete Kataloge; das aktuelle Bundle installieren |
| Nach `meson install` fehlt ein Modul (`ModuleNotFoundError`) | Modul fehlt in der Installationsliste in `meson.build`; `tests/installation.py` prüft die Vollständigkeit |
| Kein automatisches Update im Flatpak | So gewollt: Bundles werden als Einzeldatei verteilt, eine neue Version wird neu installiert |

## Mitmachen

Beiträge sind willkommen — Fehlerberichte und Pull Requests über
[GitHub Issues](https://github.com/fabiangr/solitude/issues) bzw.
[Pull Requests](https://github.com/fabiangr/solitude/pulls).

- Vor einem PR lokal `just check` ausführen; Lint und Tests müssen grün sein.
- Neue Tests als `should_*`-Methode in die thematisch passende Datei unter `tests/`.
- Änderungen an Verhalten oder Layout in kleinen, nachvollziehbaren Schritten, damit
  jeder Commit für sich prüfbar bleibt.
- Commit-Nachrichten auf Deutsch im Stil `<bereich>: <änderung>` (z. B.
  `design: Kartenrücken kontrastreicher`).
- Sicherheitslücken bitte **nicht** als öffentliches Issue melden, sondern
  vertraulich an den Maintainer (Kontakt über das GitHub-Profil).

## Entstehung

Gebaut mit [Cline](https://cline.bot), [Deepseek](https://www.deepseek.com/en/news/deepseek-v4-1-flash/) und [GLM](https://z.ai/blog/glm-5.3-flash).

## Lizenz

Solitude steht unter der [GNU General Public License v3.0 oder später](LICENSE)
(`GPL-3.0-or-later`). Copyright © 2026 Fabian Grote. Jede Python-Quelldatei trägt
einen SPDX-Kurzhinweis; das AppStream-Metainfo führt dieselbe Lizenz. Die
AppStream-Metainfo selbst steht unter `CC0-1.0`.
