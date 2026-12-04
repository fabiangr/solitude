#!/usr/bin/env python3
"""GSettings-Zugriff für solitude.

Kapselt Schema-ID, Key-Namen und Fallback-Defaults an einer Stelle:
`load_settings()` liefert ein Settings-Objekt, wenn das App-Schema mit
allen bekannten Keys installiert ist — sonst None. Aufrufer nutzen in
dem Fall die hier definierten Defaults (müssen mit dem Schema in
data/com.example.solitude.gschema.xml übereinstimmen), damit auch der
direkte Skript-Start ohne Meson-Install konsistent bleibt.
"""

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


def get_boolean(settings: Gio.Settings | None, key: str) -> bool:
    """Boolean-Einstellung lesen; ohne Settings gilt der Default."""
    if settings is None:
        return DEFAULTS[key]
    return settings.get_boolean(key)


def get_window_size(settings: Gio.Settings | None) -> tuple[int, int]:
    """Fenstergröße lesen; ohne Settings gilt der Default."""
    if settings is None:
        return DEFAULTS[KEY_WINDOW_SIZE]
    width, height = settings.get_value(KEY_WINDOW_SIZE).unpack()
    return int(width), int(height)


def set_window_size(settings: Gio.Settings | None, width: int, height: int) -> None:
    """Fenstergröße sichern; ohne Settings geschieht nichts."""
    if settings is None:
        return
    settings.set_value(KEY_WINDOW_SIZE, GLib.Variant("(ii)", (width, height)))
