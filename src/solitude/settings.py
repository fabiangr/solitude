#!/usr/bin/env python3
"""GSettings-Zugriff für Solitude.

Kapselt Schema-ID, Key-Namen und Fallback-Defaults an einer Stelle:
`Preferences` bündelt den Zugriff — mit installiertem Schema liest und
schreibt es Gio.Settings, ohne Schema (z. B. Skript-Start ohne
Installation) gelten die hier definierten Defaults (müssen mit dem
Schema in data/io.github.fabiangr.solitude.gschema.xml übereinstimmen).

Für den direkten Skript-Start wird das Schema beim Modul-Import aus
dem Projekt-Checkout bereitgestellt (_prepare_dev_schema), damit die
Präferenzen auch ohne Installation bedienbar sind.
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from gi.repository import Gio, GLib

try:
    from .app_info import APP_ID
except ImportError:  # direkter Skript-Start: python src/solitude/main.py
    from app_info import APP_ID

KEY_ANIMATE_MOVES = "animate-moves"
KEY_CONFIRM_NEW_GAME = "confirm-new-game"
KEY_WINDOW_SIZE = "window-size"

# Fallback-Defaults für den Fall, dass das Schema (in passender
# Version) nicht installiert ist
DEFAULTS = {
    KEY_ANIMATE_MOVES: True,
    KEY_CONFIRM_NEW_GAME: True,
    KEY_WINDOW_SIZE: (800, 600),
}


def load_settings() -> Gio.Settings | None:
    """Settings für das App-Schema; None ohne vollständiges Schema.

    Ein Schema, dem bekannte Keys fehlen (veraltete Installation), wird
    wie ein fehlendes behandelt — sonst wäre das Verhalten je Key eine
    Mischung aus Schema und Defaults.
    """
    source = Gio.SettingsSchemaSource.get_default()
    if source is None:
        return None
    schema = source.lookup(APP_ID, recursive=True)
    if schema is None:
        return None
    for key in DEFAULTS:
        if not schema.has_key(key):
            return None
    return Gio.Settings(schema_id=APP_ID)


class Preferences:
    """Präferenzen: Gio.Settings-Zugriff mit Fallback-Defaults.

    Null-Object über das Settings-Objekt: Ohne Schema liefern die
    Lesezugriffe die Defaults und Schreibzugriffe geschehen nicht —
    Aufrufer behandeln deshalb keinen None-Fall. `settings` bleibt für
    Diagnose und Tests zugreifbar.
    """

    def __init__(self, settings: Gio.Settings | None) -> None:
        self.settings = settings

    @classmethod
    def load(cls) -> "Preferences":
        """Präferenzen aus dem installierten Schema (oder Defaults)."""
        return cls(load_settings())

    @property
    def animate_moves(self) -> bool:
        """Kartenbewegung animieren?"""
        return self._boolean(KEY_ANIMATE_MOVES)

    @property
    def confirm_new_game(self) -> bool:
        """Vor dem Start eines neuen Spiels nachfragen?"""
        return self._boolean(KEY_CONFIRM_NEW_GAME)

    def _boolean(self, key: str) -> bool:
        """Boolean-Einstellung lesen; ohne Settings gilt der Default."""
        if self.settings is None:
            return DEFAULTS[key]
        return self.settings.get_boolean(key)

    @property
    def window_size(self) -> tuple[int, int]:
        """Gespeicherte Fenstergröße; ohne Settings gilt der Default."""
        if self.settings is None:
            return DEFAULTS[KEY_WINDOW_SIZE]
        width, height = self.settings.get_value(KEY_WINDOW_SIZE).unpack()
        return int(width), int(height)

    def save_window_size(self, width: int, height: int) -> None:
        """Fenstergröße sichern; ohne Settings geschieht nichts."""
        if self.settings is None:
            return
        self.settings.set_value(
            KEY_WINDOW_SIZE, GLib.Variant("(ii)", (width, height))
        )

    def bind_switch(self, key: str, row) -> None:
        """Schalter an die Boolean-Einstellung binden.

        Ohne Schema wäre der Schalter wirkungslos — deshalb
        deaktiviert mit dem Default statt eines toten Bindings.
        """
        if self.settings is None:
            row.set_active(bool(DEFAULTS[key]))
            row.set_sensitive(False)
            return
        self.settings.bind(key, row, "active", Gio.SettingsBindFlags.DEFAULT)


def _prepare_dev_schema() -> None:
    """Direkter Skript-Start: App-Schema aus dem Projekt-Checkout bereitstellen.

    Ohne Meson-Installation kennt GIO das App-Schema nicht — die
    Einstellungen wären wirkungslos. Liegt die Schema-Datei im Checkout
    (data/ neben src/), wird sie in ein Temp-Verzeichnis kompiliert und
    GIO über GSETTINGS_SCHEMA_DIR dorthin gezeigt. GLib liest die
    Variable lazy beim ersten Schema-Lookup; deshalb läuft das beim
    Modul-Import, bevor load_settings() aufgerufen wird. Die Dev-Quelle
    kommt mit Vorrang hinzu — System-Schemata und Tests, die die
    Variable selbst setzen (ui_support), bleiben unberührt.
    """
    if os.environ.get("GSETTINGS_SCHEMA_DIR"):
        return
    module_path = Path(__file__).resolve()
    if module_path.parents[1].name != "src":
        return  # installiertes Paket — Schema kommt aus der System-Quelle
    schema_xml = module_path.parents[2] / "data" / f"{APP_ID}.gschema.xml"
    if not schema_xml.is_file():
        return
    compiler = shutil.which("glib-compile-schemas")
    if compiler is None:
        return
    uid = getattr(os, "getuid", lambda: 0)()
    target = Path(tempfile.gettempdir()) / f"solitude-schemas-{uid}"
    try:
        target.mkdir(parents=True, exist_ok=True)
        compiled = target / "gschemas.compiled"
        # Nur bei Bedarf kompilieren (fehlend oder älter als die XML)
        if (not compiled.is_file()
                or compiled.stat().st_mtime < schema_xml.stat().st_mtime):
            subprocess.run(
                [compiler, "--targetdir", str(target), str(schema_xml.parent)],
                check=True,
                capture_output=True,
            )
    except (OSError, subprocess.SubprocessError):
        return
    os.environ["GSETTINGS_SCHEMA_DIR"] = str(target)


# Beim Import ausführen — später gesetzt wäre GSETTINGS_SCHEMA_DIR
# wirkungslos (GLib cached die Schema-Quelle beim ersten Lookup).
_prepare_dev_schema()
