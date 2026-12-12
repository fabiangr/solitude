# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""App-Identität: Der Anzeigename ist überall derselbe.

Fenstertitel, Desktop-Eintrag und AppStream zeigen „Solitude"; die
technischen Namen (App-ID, Binary) bleiben klein. Der Info-Dialog
zeigt Name, Entwickler, Version, Icon und Website auf einer Seite.
"""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import gi

gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402  (require_version geht voraus)

from solitude.app_info import (  # noqa: E402
    APP_DEVELOPER,
    APP_ID,
    APP_NAME,
    APP_VERSION,
    APP_WEBSITE,
)
from solitude.main import SolitudeApp  # noqa: E402
from ui_support import UIDragTestCase  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
BINARY = APP_ID.rsplit(".", 1)[-1]


class AppIdentity(unittest.TestCase):
    def should_use_the_display_name_in_the_desktop_entry(self):
        # given: der Desktop-Eintrag der Anwendung
        entry = (DATA / f"{APP_ID}.desktop").read_text(encoding="utf-8")

        # then: Anzeigename im Name-Feld, technisches Binary im Exec-Feld
        self.assertIn(f"Name={APP_NAME}\n", entry)
        self.assertIn(f"Exec={BINARY}\n", entry)

    def should_use_the_display_name_in_appstream(self):
        # given: die AppStream-Metainfo
        tree = ET.parse(DATA / f"{APP_ID}.metainfo.xml")

        # then: sie trägt den Anzeigenamen
        self.assertEqual(tree.getroot().findtext("name"), APP_NAME)


class AboutDialog(unittest.TestCase):
    def should_show_the_app_identity_in_the_about_dialog(self):
        # given: der vom App-Objekt gebaute Info-Dialog
        app = SolitudeApp()
        dialog = app._build_about_dialog()

        # then: er trägt die komplette App-Identität
        self.assertIsInstance(dialog, Adw.AboutDialog)
        self.assertEqual(dialog.get_application_name(), APP_NAME)
        self.assertEqual(dialog.get_version(), APP_VERSION)
        self.assertEqual(dialog.get_application_icon(), APP_ID)
        self.assertEqual(dialog.get_developer_name(), APP_DEVELOPER)
        self.assertEqual(dialog.get_website(), APP_WEBSITE)

    def should_omit_the_credits_subpage(self):
        # given: der vom App-Objekt gebaute Info-Dialog
        app = SolitudeApp()
        dialog = app._build_about_dialog()

        # then: developers/designers/documenters bleiben leer — sonst gäbe
        # es einen Mitwirkenden-Button mit einer Unterseite
        self.assertEqual(dialog.get_developers(), [])
        self.assertEqual(dialog.get_designers(), [])
        self.assertEqual(dialog.get_documenters(), [])


class WindowTitle(UIDragTestCase):
    def should_show_the_display_name_as_window_title(self):
        # given: das Hauptfenster
        # then: es trägt den Anzeigenamen als Titel
        self.assertEqual(self.win.get_title(), APP_NAME)
