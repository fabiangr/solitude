# solitude - GNOME Desktop

Eine Solitaire-Spiel-Implementierung für den GNOME-Desktop unter Verwendung von GTK 4.0 und libadwaita.

## Projektziel

Ein vollständiges Solitaire-Spiel, das native GNOME-HIG-(Human Interface Guidelines) befolgt, unter Verwendung von modernsten GTK-Technologien. Das Spiel soll als Flatpak verteilt werden und alle GNOME-Best Practices einhalten.

## Aktueller Stand

- **Status**: Projekt-Skelett erstellt und startbar
- **GTK 4.0 Anwendung**: Basisfenster mit Header und Willkommenstext funktioniert
- **Adw.Application**: Struktur implementiert und lauffähig
- **GSettings Schema**: Konfiguriert für Fenster-Präferenzen
- **GResource**: Ressourcen-Dateien sind eingerichtet
- **Meson.Build**: Build-System konfiguriert

## Technologiestack

- **GTK 4.0** mit PyGObject (GObject Introspection)
- **libadwaita** für natives GNOME-Look-and-Feel
- **Python 3.12+** mit Type Hints
- **GSettings** für anwendungsspezifische Präferenzen
- **GResource** für einbetten von UI-Ressourcen
- **Wayland** als Display-Server (sowie X11-Kompatibilität)
- **Flatpak** für Distribution

## Projektstruktur

```
solitude/
├── .venv/                    # Python virtuelle Umgebung
├── data/                     # Konfigurations- und Ressourcen-Dateien
│   ├── com.example.solitude.gschema.xml  # GSettings Schema
│   ├── com.example.solitude.desktop      # .desktop Datei für Menüs
│   ├── gsrc.gresource.xml               # GResource Konfiguration
│   └── ui/main.ui                       # UI-Definition (Glade/GTK)
├── (interne Notizen)         # nicht öffentlich
│   ├── activeContext.md
│   ├── projectbrief.md
│   ├── systemPatterns.md
│   ├── techContext.md
│   └── progress.md
├── meson.build               # Build-System Konfiguration
└── src/
    └── solitude/
        ├── __init__.py
        └── main.py           # Hauptanwendungscode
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
# Bauen (Schema/GResource-Schritte, sofern die glib-Tools vorhanden sind)
meson setup builddir
meson compile -C builddir

# Installieren, z. B. in die Nutzer-Umgebung:
meson setup builddir --prefix=$HOME/.local
meson install -C builddir
# … danach steht `solitude` in $HOME/.local/bin bereit
```

Hinweis: Für vollständige Build-Checks und das GResource-Bundle werden die
devel-Pakete benötigt (Fedora: `sudo dnf install gtk4-devel libadwaita-devel glib2-devel`).

## Entwicklungs-Roadmap (Iterationen)

Das Projekt wird in kleinen, nachvollziehbaren Iterationen entwickelt:

1. **Iteration 1**: Grundlegendes UI-Layout (Fertiggestellt)
   - Hauptfenster mit Header-Bar
   - Willkommens-Label
   - Status-Leiste

2. **Iteration 2**: Spiel-Feld und Karten-Widget
   - Solitaire-Spielfeld erstellen
   - Karten-Widget mit GTK 4.0

3. **Iteration 3**: Spiel-Mechanik
   - Karten-Ziehen und Ablegen
   - Stapeln und Verschieben

4. **Iteration 4**: GSettings Integration
   - Präferenzen-Dialog für Kartendesign
   - Rückseiten- und Vorderseiten-Optionen

5. **Iteration 5**: About-Dialog und Help
   - Erweiterte About-Informationen
   - Hilfetexte

6. **Iteration 6**: Flatpak und Sandbox-Tests
   - Flatpak-Manifest erstellen
   - Sandbox-Kompatibilität testen

## Wichtige Entscheidungen und Patterns

- **Actions steuern Menüs, Shortcuts und Bindings** - Statt direkte Widget-Bindings
- **Asynchrone Dialoge mit `finish()` Methoden** - GNOME HIG Konformität
- **Adaptive Layouts mit Breakpoints bei 600sp** - Verschiedene Fenstergrößen
- **Messung in `sp` (scale-independent pixels)** - Für Hochauflösungs-Displays
- **GSettings Schemas müssen mit `glib-compile-schemas` kompiliert werden** - Für persistente Präferenzen
- **Keine direkten Pfad-Strings, Gio.File Referenzen beibehalten** - Für Sandbox-Kompatibilität

## Lizenz

Dieses Projekt ist lizenzfrei als GNOME-Anwendung konzipiert.