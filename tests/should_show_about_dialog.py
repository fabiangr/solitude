"""Der Info-Dialog zeigt alles auf einer Seite: Name, Entwickler, Version,
Icon und Website — ohne Mitwirkenden-Unterseite.

GTK-frei (nur Widget-Bau, keine Anzeige nötig) — darum eigener
sys.path-Setup statt ui_support.
"""
import sys
import unittest
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import gi  # noqa: E402  (require_version geht voraus)

gi.require_version("Adw", "1")  # noqa: E402

from gi.repository import Adw  # noqa: E402

from solitude.app_info import (  # noqa: E402
    APP_DEVELOPER,
    APP_ID,
    APP_NAME,
    APP_VERSION,
    APP_WEBSITE,
)
from solitude.main import SolitudeApp  # noqa: E402


class TestAboutDialog(unittest.TestCase):
    def test_about_dialog_carries_app_identity(self):
        app = SolitudeApp()
        dialog = app._build_about_dialog()

        self.assertIsInstance(dialog, Adw.AboutDialog)
        self.assertEqual(dialog.get_application_name(), APP_NAME)
        self.assertEqual(dialog.get_version(), APP_VERSION)
        self.assertEqual(dialog.get_application_icon(), APP_ID)
        self.assertEqual(dialog.get_developer_name(), APP_DEVELOPER)
        self.assertEqual(dialog.get_website(), APP_WEBSITE)

    def test_about_dialog_has_no_credits_subpage(self):
        """developers bleibt leer — sonst gäbe es einen Mitwirkenden-Button."""
        app = SolitudeApp()
        dialog = app._build_about_dialog()

        self.assertEqual(dialog.get_developers(), [])
        self.assertEqual(dialog.get_designers(), [])
        self.assertEqual(dialog.get_documenters(), [])


if __name__ == "__main__":
    unittest.main()
