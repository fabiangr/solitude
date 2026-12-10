<p align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.fabiangr.solitude.svg" width="112" height="112" alt="Solitude App-Icon">
</p>

# Solitude

Klassisches Klondike-Solitaire für den GNOME-Desktop — nativ mit GTK 4 und libadwaita.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="data/branding/screenshot-dark.png">
    <img src="data/branding/screenshot-light.png" width="800"
         alt="Solitude: Klondike-Spielbrett mit Karten, Zielstapeln und Ablagestapel">
  </picture>
</p>

- Karten per Drag & Drop verschieben oder per Doppelklick auf den passenden Zielstapel befördern
- Neues Spiel mit `Strg+N`, Einstellungen mit `Strg+Komma`
- Fenstergröße, Kartenanimation und Rückfrage vor einem neuen Spiel werden dauerhaft gespeichert

## Installation & Start

Getestet unter Ubuntu/Debian und Fedora.

**Ubuntu/Debian**
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib-compile-schemas
```

**Fedora**
```bash
sudo dnf install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 glib2-devel
```

### Aus dem Checkout

```bash
PYTHONPATH=src python -m solitude.main   # kanonischer Start
python src/solitude/main.py              # alternativ: direktes Skript
```

### Installieren (Meson)

```bash
meson setup build --prefix=$HOME/.local
meson install -C build     # `solitude` liegt danach in $HOME/.local/bin
```

### Flatpak

```bash
flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51   # einmalig
flatpak-builder --user --install --force-clean flatpak-build io.github.fabiangr.solitude.yml
flatpak run io.github.fabiangr.solitude
```

### Flatpak-Bundle

Jede Version liegt zusätzlich als Einzeldatei auf der GitHub-Release-Seite
(`solitude-<version>.flatpak`). Bundles haben keine automatischen Updates —
für eine neue Version das neue Bundle installieren.

```bash
flatpak install --user ./solitude-1.0.1.flatpak
flatpak run io.github.fabiangr.solitude
```

## Tests

```bash
python tests/run_parallel.py     # alle Testfälle parallel
meson test -C build              # oder über Meson
.venv/bin/ruff check src tests   # Lint
```

UI-Tests überspringen sich automatisch, wenn keine Anzeige verfügbar ist.

## Entstehung

Gebaut mit [Cline](https://cline.bot), [Deepseek](https://www.deepseek.com/en/news/deepseek-v4-1-flash/) und [GLM](https://z.ai/blog/glm-5.3-flash).

## Lizenz

GNU General Public License v3 (siehe [LICENSE](LICENSE)); das AppStream-Metainfo
führt sie als `GPL-3.0-only`.
