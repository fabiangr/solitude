# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""App-Identität von Solitude — die eine autoritative Quelle.

Diese Datei ist bewusst GTK-frei und ohne relative Importe, damit sie
sowohl als Paketmodul als auch beim direkten Skript-Start ladbar ist.
Meson leitet die Projekt-Version aus APP_VERSION ab; die Dateinamen von
GSettings-Schema und Desktop-Eintrag in data/ folgen dem Wert von
APP_ID (Konvention: <APP_ID>.gschema.xml / <APP_ID>.desktop). Die
APP_ID ist das Reverse-DNS-Gegenstück zur Repo-URL in APP_WEBSITE
(https://github.com/fabiangr/solitude → io.github.fabiangr.solitude),
wie es die GNOME-Konvention für GitHub-Projekte vorsieht.
"""

APP_ID = "io.github.fabiangr.solitude"  # Reverse-DNS zur Repo-URL (APP_WEBSITE)
APP_NAME = "Solitude"
APP_VERSION = "1.0.1"
APP_DEVELOPER = "Fabian Grote"
APP_WEBSITE = "https://github.com/fabiangr/solitude"
