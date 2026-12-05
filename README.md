# solitude - GNOME Desktop

Eine Solitaire-Spiel-Implementierung für den GNOME-Desktop unter Verwendung von GTK 4.0 und libadwaita.

## Projektziel

Ein vollständiges Solitaire-Spiel, das native GNOME-HIG-(Human Interface Guidelines) befolgt, unter Verwendung von modernsten GTK-Technologien. Das Spiel soll als Flatpak verteilt werden und alle GNOME-Best Practices einhalten.

## Aktueller Stand

- **Status**: Spielbare Karten-Ausgabe, App installierbar
- **Spielmechanik**: Klondike-Regeln mit TDD-Unit-Tests (tests/)
- **GTK 4.0 Anwendung**: Fenster mit HeaderBar, „Neu"-Button (`Strg+N`), Primär-Menü (Einstellungen `Strg+Komma`, Info) und Karten-Feld
- **Karten**: Cairo-gezeichnete Spielkarten (`CardWidget`) mit Rückseiten
- **Spielmodell**: Stock, Waste, 4 Foundations, 7 Tableau getrennt vom UI (`game.py`, GTK-frei); die Klondike-Zugregeln kennt jeder Stapeltyp selbst (Polymorphie), `Game` orchestriert nur
- **Startlayout**: klassisches Klondike-Arrangement (oben Stock/Waste/Foundations, darunter 7 überlappende Spielsäulen)
- **GSettings**: Fenstergröße, Gleit-Animation und Rückfrage vor „Neu“ werden persistiert; Präferenzen-Dialog im Primär-Menü (`Preferences`-Objekt kapselt den Zugriff inkl. Fallback-Defaults)
- **Meson.Build**: Setup, Compile und Install (destdir) laufen durch

## Technologiestack

- **GTK 4.0** mit PyGObject (GObject Introspection)
- **libadwaita** für natives GNOME-Look-and-Feel
- **Python 3.12+** mit Type Hints
- **GSettings** für anwendungsspezifische Präferenzen
- **Wayland** als Display-Server (sowie X11-Kompatibilität)
- **Flatpak** für Distribution

## Projektstruktur

```
solitude/
├── .venv/                    # Python virtuelle Umgebung
├── data/                     # Installations- und Konfigurations-Dateien
│   ├── io.github.fabiangr.solitude.gschema.xml  # GSettings Schema (Fenstergröße, Verhalten)
│   ├── io.github.fabiangr.solitude.desktop      # .desktop Datei für Menüs
│   ├── icons/hicolor/scalable/apps/      # SVG-App-Icon (Desktop-Eintrag + Info-Dialog)
│   └── solitude-launcher.in              # Template für bin/solitude
├── meson.build               # Build-System Konfiguration
└── src/
    └── solitude/
        ├── __init__.py
        ├── app_info.py       # App-Identität (APP_ID, Name, Version — eine Quelle)
        ├── board_layout.py   # Brett-Geometrie: Grundriss, Skalierung, Layout (GTK-frei)
        ├── board_view.py     # Spielbrett-Widget: Einträge, Maßstab, Treffertest
        ├── main.py           # App und Fenster: Eingaben, Zug-Orchestrierung, Dialoge
        ├── game.py           # Spielmodell: Karten und Stapel mit ihren Zugregeln
        ├── glide.py          # Gleit-Animation für Schwebekarten
        ├── settings.py       # Preferences-Objekt: Keys, Defaults, GSettings-Zugriff
        └── card_widget.py    # Cairo-gezeichnete Spielkarten
├── tests/
│   ├── helpers.py             # Gemeinsame Helfer für die Spielmechanik-Tests
│   ├── ui_support.py          # Gemeinsame UI-Testbasis (skip ohne Anzeige)
│   ├── run_parallel.py        # Paralleler Test-Runner (Worker-Prozesse)
│   └── should_*.py            # je ein Testfall pro Datei (should_<beschreibung>.py)
```

## Schnellstart

### Voraussetzungen

Die Anwendung wurde unter Ubuntu/Debian und Fedora getestet. Wähle die entsprechende Befehlszeile für dein Distribution:

**Ubuntu/Debian:**
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib-compile-schemas
```

**Fedora:**
```bash
sudo dnf install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib2-devel
```

### Ausführen

```bash
# In Projektverzeichnis wechseln
cd solitude

# Virtuelle Umgebung aktivieren
source .venv/bin/activate

# Anwendung starten
python src/solitude/main.py
```

Alternativ kann die Anwendung mit meson gebaut und installiert werden:

```bash
# Bauen (Schema-Kompilierung läuft im post_install-Schritt)
meson setup build
meson compile -C build

# Installieren, z. B. in die Nutzer-Umgebung:
meson setup build --prefix=$HOME/.local
meson install -C build
# … danach steht `solitude` in $HOME/.local/bin bereit
```

Hinweis: Ohne devel-Pakete laufen die pkg-config-Checks in meson.build bewusst
weich und geben nur einen Hinweis aus. Für vollständige Build-Checks:
`sudo dnf install gtk4-devel libadwaita-devel glib2-devel`.

### Flatpak

Bauen, installieren und starten als Flatpak (Nutzer-Installation):

```bash
# Einmalig: Runtime und SDK (GNOME 51)
flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51

# Bauen und installieren (aus dem Projektverzeichnis)
flatpak-builder --user --install --force-clean flatpak-build io.github.fabiangr.solitude.yml

# Starten
flatpak run io.github.fabiangr.solitude
```

Das Manifest `io.github.fabiangr.solitude.yml` nutzt das lokale Verzeichnis
als Quelle (Entwickler-Build); die Sandbox erhält nur Wayland/X11-Zugriff
und GPU-Rendern (`finish-args`) — kein Netzwerk, keine Dateisystem-Zugriffe.
Der Meson-`post_install`-Schritt kompiliert das GSettings-Schema direkt in
die Flatpak-Instanz (`/app`), die Einstellungen funktionieren also in der
Sandbox vollständig.

### Tests

Die Spielmechanik ist TDD-getrieben mit Unit-Tests abgedeckt. Jeder Testfall
liegt in einer eigenen Datei `tests/should_<beschreibung>.py`:

```bash
# Parallel (Default: so viele Worker wie CPU-Kerne, steuerbar mit -j)
python tests/run_parallel.py

# Oder über Meson (nutzt den parallelen Runner)
meson test -C build

# Sequentiell, falls gewünscht
python -m unittest discover -s tests -p 'should_*.py'

# Lint (ruff; als Meson-Test "lint" automatisch, sobald ruff im PATH liegt)
.venv/bin/ruff check src tests
```

Die Dateien `should_*` um `game.py` prüfen die GTK-freie Spiellogik
(Ziehen, Ablegen, Aufdecken, Recycling, Gewinnbedingung) und nutzen die
Helfer aus `tests/helpers.py`. Die UI-Tests zur Drag-&-Drop-Integration
bauen auf der gemeinsamen Basis `tests/ui_support.py` auf und überspringen
sich automatisch, wenn keine GTK-Anzeige verfügbar ist. Der Runner
`tests/run_parallel.py` verteilt die Testfälle per Round-Robin auf
Worker-Prozesse (jeder Worker mit eigener GTK-Anzeige-Verbindung) und
schlägt fehl, sobald ein Testfall fehlschlägt; neue `should_*`-Dateien
werden zur Laufzeit erkannt, ganz ohne Meson-Reconfigure.

## Entwicklungs-Roadmap (Iterationen)

Das Projekt wird in kleinen, nachvollziehbaren Iterationen entwickelt:

1. **Iteration 1** ✅: UI-Grundlagen stabilisiert (CSS-Pfad-Bug, `get_children()`-Fix, ungültiges `text-align` im CSS)
2. **Iteration 2** ✅: Kartenoptik – Cairo-CardWidget mit Poker-Proportionen, Eck-Indizes, Vektor-Suit-Symbolen und Rückseiten
3. **Iteration 3** ✅: Spielzustand bereinigt – Zustand im Fenster, `app.new-game`-Action, Tastenkürzel `Strg+N`
4. **Iteration 4** ✅: Build-Grundlage – Meson setup/compile/install, Python-Paket + Launcher, Schema, Desktop-Eintrag
5. **Iteration 5** ✅: Spielmodell (Stock, Waste, 4 Foundation, 7 Tableau) getrennt vom UI + klassisches Klondike-Startlayout
6. **Iteration 6** ✅: Klondike-Spielmechanik per Drag & Drop (Ziehen, Ablegen, Aufdecken, Recycling) inkl. Gewinnbedingung
7. **Iteration 7**: GSettings/Präferenzen-Dialog ✅ (Fenstergröße merken, Gleit-Animation, Rückfrage vor „Neu“; Flatpak-Manifest folgt als eigene Stufe)

## Wichtige Entscheidungen und Patterns

- **Actions steuern Menüs, Shortcuts und Bindings** - Statt direkte Widget-Bindings
- **Asynchrone Dialoge mit `finish()` Methoden** - GNOME HIG Konformität
- **Adaptive Layouts mit Breakpoints bei 600sp** - Verschiedene Fenstergrößen
- **Messung in `sp` (scale-independent pixels)** - Für Hochauflösungs-Displays
- **GSettings Schemas müssen mit `glib-compile-schemas` kompiliert werden** - Für persistente Präferenzen
- **Keine direkten Pfad-Strings, Gio.File Referenzen beibehalten** - Für Sandbox-Kompatibilität

## Lizenz

Dieses Projekt ist unter der **GNU General Public License v3** lizenziert
(siehe [LICENSE](LICENSE)); das AppStream-Metainfo führt sie als
`GPL-3.0-only`.