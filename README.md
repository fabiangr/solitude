# solitude

Klassisches Klondike-Solitaire für den GNOME-Desktop — nativ mit GTK 4 und
libadwaita nach den GNOME Human Interface Guidelines.

**Spielen:** Karten per Drag & Drop verschieben oder per Doppelklick direkt
auf den passenden Zielstapel befördern. Neues Spiel mit `Strg+N`,
Einstellungen mit `Strg+Komma`. Fenstergröße, Kartenanimation und die
Rückfrage vor einem neuen Spiel werden dauerhaft gespeichert.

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

## Tests

```bash
python tests/run_parallel.py                      # alle Testfälle parallel
meson test -C build                               # oder über Meson
.venv/bin/ruff check src tests                    # Lint
```

## Entstehung

Dieses Projekt wurde mit Unterstützung von [Cline](https://cline.bot) gebaut —
einem KI-Coding-Agenten, der Code, Tests und Paketierung in kleinen
Iterationen begleitet hat.

## Lizenz

Dieses Projekt ist unter der **GNU General Public License v3** lizenziert
(siehe [LICENSE](LICENSE)); das AppStream-Metainfo führt sie als
`GPL-3.0-only`.
