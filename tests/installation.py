# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installation: Was installiert wird, muss vollständig sein.

Meson, Flatpak und jede Distribution bauen aus derselben Quelle. Fehlt in
`meson.build` ein Modul, bricht die installierte App beim Start mit
ImportError ab; fehlt eine Ressource, fehlen Icon, Desktop-Eintrag oder
GSettings-Schema. Beim Start aus dem Checkout fällt beides nicht auf, weil
dort die Dev-Fallbacks (dev_checkout) greifen — deshalb prüfen diese Tests
die Installationsliste direkt.

Für Flatpak gilt zusätzlich: Das Release ist ein Einzeldatei-Bundle, und
`flatpak build-bundle` packt nur den App-Ref ein. Übersetzungen müssen
deshalb in der App liegen — lagert flatpak-builder sie in die separate
`.Locale`-Erweiterung aus, fehlt der Katalog in jedem Bundle.
"""
import re
import unittest
from pathlib import Path

from solitude.app_info import APP_ID

ROOT = Path(__file__).resolve().parents[1]
SRC_PACKAGE = ROOT / "src" / "solitude"
MESON = ROOT / "meson.build"
MANIFEST = ROOT / f"{APP_ID}.yml"
BINARY = APP_ID.rsplit(".", 1)[-1]

RESOURCES = (
    f"data/{APP_ID}.desktop",
    f"data/{APP_ID}.metainfo.xml",
    f"data/{APP_ID}.gschema.xml",
    f"data/icons/hicolor/scalable/apps/{APP_ID}.svg",
    f"data/icons/hicolor/scalable/apps/{APP_ID}-symbolic.svg",
)


def manifest_value(key: str) -> str | None:
    """Wert eines Top-Level-Schlüssels aus dem Flatpak-Manifest."""
    text = MANIFEST.read_text(encoding="utf-8")
    match = re.search(rf"^{key}: (.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


class MesonInstallation(unittest.TestCase):
    def should_install_every_python_module(self):
        # given: alle Module des Pakets und die Installationsliste
        modules = {path.name for path in SRC_PACKAGE.glob("*.py")}
        listed = set(
            re.findall(
                r"src/solitude/([a-z0-9_]+\.py)", MESON.read_text(encoding="utf-8")
            )
        )

        # then: kein Modul ist vergessen — sonst fehlt es in jedes Paket
        self.assertEqual(set(), modules - listed, "Modul fehlt in meson.build")

    def should_install_the_app_resources(self):
        # given: die Ressourcen, ohne die die installierte App unvollständig ist
        install = MESON.read_text(encoding="utf-8")

        # then: alle existieren und stehen in der Installationsliste
        for resource in RESOURCES:
            with self.subTest(resource=resource):
                self.assertTrue((ROOT / resource).is_file())
                self.assertIn(resource, install)


class FlatpakManifest(unittest.TestCase):
    def should_use_the_app_id_of_the_application(self):
        # given: das Flatpak-Manifest
        # then: seine ID ist die App-ID (Reverse-DNS zur Projekt-URL)
        self.assertEqual(APP_ID, manifest_value("app-id"))

    def should_launch_the_installed_binary(self):
        # given: das Flatpak-Manifest
        # then: der Startbefehl ist das installierte Binary
        self.assertEqual(BINARY, manifest_value("command"))

    def should_build_against_the_gnome_runtime(self):
        # given: das Flatpak-Manifest
        # then: es baut gegen die GNOME-Runtime (nicht gegen den Host)
        self.assertEqual("org.gnome.Platform", manifest_value("runtime"))
        self.assertEqual("org.gnome.Sdk", manifest_value("sdk"))

    def should_ship_translations_inside_the_app(self):
        # given: das Flatpak-Manifest (Release = Einzeldatei-Bundle)
        # when: flatpak-builder die Übersetzungen auslagern würde
        #       (Default separate-locales: true → .Locale-Erweiterung)
        # then: bleibt der Katalog in der App — das Bundle enthält nur den
        #       App-Ref, sonst fehlt die Erweiterung und die App bleibt
        #       trotz deutscher Systemsprache englisch
        self.assertEqual("false", manifest_value("separate-locales"))


if __name__ == "__main__":
    unittest.main()
