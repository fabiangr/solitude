# Solitude — Entwicklungsaufgaben in Kurzform.
#
#   just            Übersicht aller Rezepte (`just --list`)
#   just run        App aus dem Checkout starten
#   just check      Lint + Tests (was die CI prüft)
#
# Konvention: Rezeptnamen englisch, Beschreibungen deutsch. `just --list`
# zeigt als Beschreibung die letzte Kommentarzeile über dem Rezept.

# Installations-Prefix für `just install`; überschreibbar per PREFIX=…
# home_directory() statt "$HOME/.local" hält Pfade mit Leerzeichen heil.
prefix := env("PREFIX", home_directory() + "/.local")

# Python und ruff aus der lokalen .venv, sonst aus dem System.
# (Der Vergleich mit "true" ist nötig, weil just in if nur Vergleiche kennt.)
python := if path_exists(".venv/bin/python") == "true" { ".venv/bin/python" } else { "python3" }
ruff := if path_exists(".venv/bin/ruff") == "true" { ".venv/bin/ruff" } else { "ruff" }


# Übersicht der Rezepte (Standardziel bei `just` ohne Argument)
default:
    @just --list


# Schema- und Icon-Fallback greifen beim Checkout-Start über
# src/solitude/dev_checkout.py — eine Installation ist nicht nötig.

# App aus dem Checkout starten
run:
    PYTHONPATH=src {{python}} -m solitude.main


# --reconfigure macht das Rezept idempotent, auch in einem leeren Verzeichnis.

# Meson-Build-Verzeichnis konfigurieren (Prefix: PREFIX oder $HOME/.local)
setup:
    meson setup --reconfigure --prefix="{{prefix}}" build


# Bauen und Installationsdateien erzeugen
build: setup
    meson compile -C build


# Nach PREFIX installieren (Default: $HOME/.local)
install: build
    meson install -C build


# Achtung: just hängt Folgewörter als Argument an `test` — Lint+Test deshalb
# als `just check` oder `just lint test` aufrufen, nicht umgekehrt.

# Alle Testfälle parallel ausführen (optional: Worker-Zahl, z. B. `just test 2`)
test jobs="":
    {{python}} tests/run_parallel.py {{ if jobs == "" { "" } else { "-j " + jobs } }}


# Lint mit ruff (Regeln: ruff.toml)
lint:
    {{ruff}} check src tests


# Was die CI prüft: erst Lint, dann alle Tests
check: lint test


# Testsuite über Meson ausführen (inkl. Lint-Test)
test-meson: setup
    meson test -C build --print-errorlogs


# Gettext-Vorlage po/solitude.pot neu erzeugen (Meson-Ziel)
pot: setup
    ninja -C build solitude-pot


# App-Version ausgeben (autoritative Quelle: src/solitude/app_info.py)
version:
    @sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' src/solitude/app_info.py


# Flatpak-Entwicklungsbuild aus dem Arbeitsbaum bauen und installieren
flatpak:
    flatpak-builder --user --install --force-clean flatpak-build \
        io.github.fabiangr.solitude.yml


# Installierte Flatpak-App starten
flatpak-run:
    flatpak run io.github.fabiangr.solitude


# Gleiche Schritte wie .github/workflows/release.yml; Shebang-Rezept, weil
# die Version über mehrere Kommandos hinweg gebraucht wird.

# Release-Bundle solitude-<version>.flatpak bauen
bundle:
    #!/usr/bin/env bash
    set -euo pipefail
    flatpak-builder --user --disable-rofiles-fuse --install-deps-from=flathub \
        --repo=repo --force-clean build-flatpak io.github.fabiangr.solitude.yml
    version=$(sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' src/solitude/app_info.py)
    flatpak build-bundle repo "solitude-$version.flatpak" io.github.fabiangr.solitude
    ls -lh "solitude-$version.flatpak"


# Build-Artefakte entfernen (Meson-Konfiguration bleibt erhalten)
clean:
    -ninja -C build clean


# Build-Verzeichnis komplett löschen (fragt nach)
[confirm("Build-Verzeichnis build/ löschen?")]
distclean:
    rm -rf build
