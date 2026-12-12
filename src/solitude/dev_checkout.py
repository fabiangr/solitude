#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Erkennung des Quellbaum-Starts (Checkout) für die Dev-Fallbacks.

Beim direkten Start aus dem Checkout (`python -m solitude.main`) fehlen
installationsabhängige Ressourcen (GSettings-Schema, App-Icon). Liegt das
Paket unter `src/solitude`, dient das benachbarte `data/`-Verzeichnis als
Quelle. Installiert (z. B. site-packages) existiert kein `src`-Elternteil —
die Fallbacks entfallen dann.
"""

from __future__ import annotations

from pathlib import Path


def checkout_root() -> Path | None:
    """Projektwurzel des Checkouts oder None (installiertes Paket).

    Prüft nur die Verzeichnisstruktur (`src/solitude/...` mit `data/`
    daneben) — keine Installation, keine Seiteneffekte.
    """
    module_path = Path(__file__).resolve()
    if module_path.parents[1].name != "src":
        return None
    root = module_path.parents[2]
    return root if (root / "data").is_dir() else None
