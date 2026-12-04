"""App-Identität von solitude — die eine autoritative Quelle.

Diese Datei ist bewusst GTK-frei und ohne relative Importe, damit sie
sowohl als Paketmodul als auch beim direkten Skript-Start ladbar ist.
Meson leitet die Projekt-Version aus APP_VERSION ab; die Dateinamen von
GSettings-Schema und Desktop-Eintrag in data/ folgen dem Wert von
APP_ID (Konvention: <APP_ID>.gschema.xml / <APP_ID>.desktop).
"""

APP_ID = "com.example.solitude"
APP_NAME = "solitude"
APP_VERSION = "1.0.0"
APP_DEVELOPER = "Fabian Grote"
APP_WEBSITE = "https://github.com/fabiangr/solitude"