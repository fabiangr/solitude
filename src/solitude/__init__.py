# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Solitude – Solitaire für GNOME (Python/GTK4 + libadwaita).

Die App-Identität (ID, Name, Version) liegt als autoritative Quelle in
`app_info.py` und wird von hier re-exportiert.
"""

from .app_info import APP_ID, APP_NAME, APP_VERSION

__all__ = ["APP_ID", "APP_NAME", "APP_VERSION"]