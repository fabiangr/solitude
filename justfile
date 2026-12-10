# Solitude — Entwicklungsaufgaben in Kurzform.
#
#   just            Übersicht aller Rezepte (`just --list`)
#   just run        App aus dem Checkout starten
#   just check      Lint + Tests (was die CI prüft)
#
# Konvention: Rezeptnamen englisch (Nähe zu den Werkzeugen), Beschreibungen
# deutsch. `just --list` zeigt als Beschreibung die letzte Kommentarzeile
# direkt über dem Rezept — deshalb steht dort immer eine Kurzzeile, längere
# Begründungen stehen mit Leerzeile getrennt darüber. Die Kommandos selbst
# sind die aus README.md (Abschnitte „Installation & Start“ und „Tests“),
# damit Handarbeit und justfile nicht auseinanderlaufen.

# Installations-Prefix für `just install`; überschreibbar per PREFIX=…
# home_directory() statt "$HOME/.local", damit Pfade mit Leerzeichen heil
# bleiben (kein Shell-Globbing beim Übergeben an Meson).
prefix := env("PREFIX", home_directory() + "/.local")

# Der Vergleich mit "true" ist nötig, weil just als if-Bedingung nur
# Vergleiche akzeptiert (ein nackter path_exists()-Aufruf verlangt das
# veraltete `set lists`).
# Python aus der lokalen .venv (--system-site-packages, siehe pyvenv.cfg),
# sonst das System-Python — dieselbe Reihenfolge wie beim manuellen Start.
python := if path_exists(".venv/bin/python") == "true" { ".venv/bin/python" } else { "python3" }

# ruff ebenso aus der .venv. Fehlt ruff ganz, schlägt `just lint` mit einer
# klaren Meldung fehl; der Meson-Test „lint“ überspringt sich in dem Fall
# bewusst (siehe meson.build).
ruff := if path_exists(".venv/bin/ruff") == "true" { ".venv/bin/ruff" } else { "ruff" }


# Übersicht der Rezepte (Standardziel bei `just` ohne Argument)
default:
    @just --list


# PYTHONPATH=src wie beim manuellen Start; Schema- und Icon-Fallbacks
# greifen über src/solitude/dev_checkout.py, eine Installation ist nicht
# nötig.

# App aus dem Checkout starten
run:
    PYTHONPATH=src {{python}} -m solitude.main


# --reconfigure macht das Rezept idempotent: Es funktioniert beim ersten
# Mal (auch in einem leeren Verzeichnis) und übernimmt später geänderte
# Optionen, z. B. ein anderes PREFIX.

# Meson-Build-Verzeichnis konfigurieren (Prefix: PREFIX oder $HOME/.local)
setup:
    meson setup --reconfigure --prefix="{{prefix}}" build


# meson.compile konfiguriert bei Änderungen an meson.build selbst neu,
# deshalb genügt setup als Voraussetzung.

# Bauen und Installationsdateien erzeugen
build: setup
    meson compile -C build


# Danach steht `solitude` in $PREFIX/bin bereit (README: „Installieren“).

# Nach PREFIX installieren (Default: $HOME/.local)
install: build
    meson install -C build


# Nutzt denselben Runner wie die Meson-Suite (tests/run_parallel.py). Die
# Worker-Zahl ist optional: `just test 2` entspricht `-j 2`, ohne Argument
# gilt der Default min(Kerne, 4). Achtung: just reicht folgende Wörter als
# Argument an `test` weiter — Lint+Test deshalb als `just check` oder
# `just lint test` aufrufen, nicht umgekehrt.

# Alle Testfälle parallel ausführen (optional: Worker-Zahl)
test jobs="":
    {{python}} tests/run_parallel.py {{ if jobs == "" { "" } else { "-j " + jobs } }}


# Lint mit ruff (Regeln: ruff.toml)
lint:
    {{ruff}} check src tests


# Was die CI prüft: erst Lint, dann alle Tests
check: lint test


# Der Lint-Test ist dort mitregistriert, sofern ruff auffindbar ist
# (siehe meson.build).

# Testsuite über Meson ausführen (inkl. Lint-Test)
test-meson: setup
    meson test -C build --print-errorlogs


# Gettext-Vorlage po/solitude.pot neu erzeugen (Meson-Ziel)
pot: setup
    ninja -C build solitude-pot


# Dort liegt die autoritative App-Identität; Meson leitet die
# Projekt-Version ebenfalls daraus ab.

# App-Version ausgeben
version:
    @sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' src/solitude/app_info.py


# Flatpak-Entwicklungsbuild aus dem Arbeitsbaum bauen und installieren
flatpak:
    flatpak-builder --user --install --force-clean flatpak-build \
        io.github.fabiangr.solitude.yml


# Installierte Flatpak-App starten
flatpak-run:
    flatpak run io.github.fabiangr.solitude


# Lokal dieselben Schritte wie .github/workflows/release.yml. Shebang-
# Rezept, weil die Version in einer Variablen über mehrere Kommandos
# hinweg gebraucht wird (jede normale Rezeptzeile läuft in eigener Shell).

# Release-Bundle solitude-<version>.flatpak bauen
bundle:
    #!/usr/bin/env bash
    set -euo pipefail
    flatpak-builder --user --disable-rofiles-fuse --install-deps-from=flathub \
        --repo=repo --force-clean build-flatpak io.github.fabiangr.solitude.yml
    version=$(sed -n 's/^APP_VERSION = "\(.*\)"/\1/p' src/solitude/app_info.py)
    flatpak build-bundle repo "solitude-$version.flatpak" io.github.fabiangr.solitude
    ls -lh "solitude-$version.flatpak"


# Behält die Meson-Konfiguration, damit `just build` sofort wieder läuft.

# Build-Artefakte entfernen
clean:
    -ninja -C build clean


# Danach konfiguriert `just build` (über setup) von Grund auf neu.

# Build-Verzeichnis komplett löschen (fragt nach)
[confirm("Build-Verzeichnis build/ löschen?")]
distclean:
    rm -rf build
