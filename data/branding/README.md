# Branding-Assets

## Screenshots

`screenshot-light.png` und `screenshot-dark.png` zeigen ein Mittelspiel mit
deutscher Oberfläche in beiden Themes. Die README bindet sie per `<picture>`
mit `prefers-color-scheme` ein (hell/dunkel folgt der GitHub-Einstellung).
Gerendert aus dem laufenden Fenster in 2× Auflösung, ohne Nachbearbeitung —
nach Design-Änderungen neu aufnehmen.

## Social Preview

`social-preview.svg` ist die Zeichenquelle der GitHub-Vorschau (1280×640),
`social-preview.png` das gerenderte Bild. Beide verwenden die Farben und die
Kartenform des App-Icons (`data/icons/hicolor/scalable/apps/…svg`, Werte aus
`src/solitude/design.py`).

## PNG neu rendern

```bash
inkscape --export-type=png --export-width=1280 \
    --export-filename=data/branding/social-preview.png \
    data/branding/social-preview.svg
```

## In GitHub hinterlegen

- **Repository-Vorschau** (Link-Karten, Social Media): Settings → General →
  Social preview → `data/branding/social-preview.png` hochladen.
- **Repo-/Organisations-Avatar**: Das Bild neben dem Repo-Namen ist der Avatar
  des Kontos bzw. der Organisation — dort `social-preview.png` (oder ein
  quadratischer Ausschnitt des App-Icons) hinterlegen.
