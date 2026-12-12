#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Internationalisierung (gettext) für Solitude — Grundgerüst für Sprachen.

Aufbau nach den GNOME-/GTK-Konventionen für gettext:

* **Quellsprache ist Englisch.** Die in den Modulen sichtbaren Texte sind
  die gettext-``msgids`` (englisch). Übersetzungen liegen als
  ``po/<sprache>.po`` vor. Weil gettext für fehlende Kataloge den
  ``msgid`` zurückgibt, ist Englisch automatisch der **Fallback** für
  alle Sprachen ohne eigenen Katalog.
* ``install()`` bindet beim Start das Textdomain an das Verzeichnis mit
  den kompilierten Katalogen. Die Sprache wählt gettext aus der
  Systemumgebung (``LANGUAGE``, ``LC_MESSAGES``, ``LANG``) — die
  systemseitig eingestellte Sprache wird also ohne Zusatzcode
  berücksichtigt.
* Installiert liefert Meson (``po/meson.build``) die Kataloge nach
  ``<prefix>/share/locale``. Beim Start aus dem Checkout (ohne
  Installation) werden die ``.po``-Dateien bei Bedarf per ``msgfmt`` in
  ein temporäres Verzeichnis kompiliert — dieselbe Idee wie
  ``prepare_dev_schema`` in ``settings.py``.

Eine neue Sprache ergänzen: ``po/<sprache>.po`` anlegen, den Sprachcode
in ``po/LINGUAS`` eintragen, neu bauen — fertig. Werte, die gettext nicht
auflösen kann, bleiben englisch.
"""

from __future__ import annotations

import atexit
import gettext as _gettext
import locale
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .dev_checkout import checkout_root

# Gettext-Domain. Muss zugleich der Domain in po/meson.build entsprechen
# (dort ``i18n.gettext(meson.project_name())`` = "solitude"), sonst findet
# gettext den Katalog unter share/locale nicht.
GETTEXT_PACKAGE = "solitude"

#: Übersetzungsfunktion für Quelltexte: ``from .i18n import _`` und dann
#: ``_("New Game")``. Der Lookup erfolgt erst beim Aufruf, damit die
#: Texte zur Laufzeit die gebundene Sprache nutzen (nicht beim Import).
_ = _gettext.gettext

_dev_directory: Path | None | bool = False  # False = noch nicht berechnet


def install() -> None:
    """Bindet das Textdomain an die aktuelle Systemsprache (idempotent).

    ``locale.setlocale`` aktiviert die aus der Umgebung gewählte Locale
    (für GTK/GLib und gettext); Fehler bei unvollständigen Locales werden
    bewusst ignoriert — gettext liest ``LANGUAGE``/``LANG`` dann direkt.
    Danach zeigen alle ``gettext``-Aufrufe auf das Katalogverzeichnis.
    """
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass  # Locale nicht installiert — gettext nutzt die Umgebung
    directory = locale_directory()
    if directory is not None:
        _gettext.bindtextdomain(GETTEXT_PACKAGE, str(directory))
        try:
            # Auch der C-/GLib-Ebene bekannt machen (g_dgettext); fehlt die
            # Funktion, betrifft es nur GLib-eigene Übersetzungen.
            locale.bindtextdomain(GETTEXT_PACKAGE, str(directory))
        except (AttributeError, OSError):
            pass
    _gettext.textdomain(GETTEXT_PACKAGE)


def locale_directory() -> Path | None:
    """Verzeichnis mit den kompilierten Katalogen (``.../locale``) oder None.

    ``SOLITUDE_LOCALEDIR`` übersteuert die Ermittlung (z. B. Flatpak oder
    Tests). Sonst gewinnt der Checkout-Fallback (kompiliert aus ``po/``),
    andernfalls das installierte ``share/locale``.
    """
    override = os.environ.get("SOLITUDE_LOCALEDIR")
    if override:
        return Path(override)
    dev = _dev_locale_directory()
    if dev is not None:
        return dev
    return _installed_locale_directory()


def catalog(languages: list[str] | None = None) -> _gettext.NullTranslations:
    """Katalog für eine feste Sprachliste — ohne System-Aushandlung.

    ``languages=None`` nutzt die Systemsprache. Für nicht unterstützte
    Sprachen (oder wenn gar kein Katalog vorliegt) greift ``fallback`` und
    der englische ``msgid`` wird zurückgegeben. Nützlich für Tests und für
    Vorab-Ansichten einer Sprache.
    """
    directory = locale_directory()
    if directory is None:
        return _gettext.NullTranslations()
    return _gettext.translation(
        GETTEXT_PACKAGE,
        localedir=str(directory),
        languages=languages,
        fallback=True,
    )


def available(language: str) -> bool:
    """Liegt für ``language`` ein kompilierter Katalog vor?"""
    directory = locale_directory()
    if directory is None:
        return False
    mo = directory / language / "LC_MESSAGES" / f"{GETTEXT_PACKAGE}.mo"
    return mo.is_file()


def _dev_locale_directory() -> Path | None:
    """Checkout-Fallback: ``po/*.po`` in ein Temp-Verzeichnis kompilieren.

    Pro Prozess ein eigenes Temp-Verzeichnis (``mkdtemp``): parallele
    Test-Worker und App-Instanzen kollidieren so nicht beim Schreiben.
    Ohne ``msgfmt`` oder ohne ``po/`` gibt es keinen Fallback (``None``) —
    dann bleibt es bei den englischen Quelltexten.
    """
    global _dev_directory
    if _dev_directory is not False:
        return _dev_directory  # type: ignore[return-value]
    root = checkout_root()
    if root is None:
        _dev_directory = None
        return None
    po_dir = root / "po"
    if not po_dir.is_dir():
        _dev_directory = None
        return None
    msgfmt = shutil.which("msgfmt")
    if msgfmt is None:
        _dev_directory = None
        return None
    target = Path(tempfile.mkdtemp(prefix="solitude-locale-"))
    atexit.register(shutil.rmtree, target, ignore_errors=True)
    try:
        for po in sorted(po_dir.glob("*.po")):
            mo = target / po.stem / "LC_MESSAGES" / f"{GETTEXT_PACKAGE}.mo"
            mo.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [msgfmt, "-c", "-o", str(mo), str(po)],
                check=True,
                capture_output=True,
            )
    except (OSError, subprocess.SubprocessError):
        _dev_directory = None
        return None
    _dev_directory = target
    return target


def _installed_locale_directory() -> Path | None:
    """Installiertes ``share/locale`` neben dem Paket bzw. im Prefix."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "share" / "locale"
        if candidate.is_dir():
            return candidate
    candidate = Path(sys.prefix) / "share" / "locale"
    return candidate if candidate.is_dir() else None

