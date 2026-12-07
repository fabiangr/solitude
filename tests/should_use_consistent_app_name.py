"""Der Anzeigename ist überall derselbe: Fenstertitel, Desktop-Eintrag, AppStream.

Technische Namen bleiben klein (App-ID, Binary, Schema, Paket) — sichtbar ist
nur „Solitude“. Der Test hält beides auseinander und verhindert, dass die
Anzeigenamen auseinanderlaufen.
"""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from ui_support import UIDragTestCase  # noqa: E402

from solitude.app_info import APP_ID, APP_NAME  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
BINARY = APP_ID.rsplit(".", 1)[-1]


class TestAppNameIsConsistent(unittest.TestCase):
    def test_display_name_is_capitalised(self):
        self.assertEqual(APP_NAME, "Solitude")

    def test_app_id_stays_lowercase(self):
        self.assertEqual(APP_ID, APP_ID.lower())

    def test_desktop_entry_uses_display_name_and_technical_binary(self):
        entry = (DATA / f"{APP_ID}.desktop").read_text(encoding="utf-8")
        self.assertIn(f"Name={APP_NAME}\n", entry)
        self.assertIn(f"Exec={BINARY}\n", entry)

    def test_appstream_uses_display_name(self):
        tree = ET.parse(DATA / f"{APP_ID}.metainfo.xml")
        self.assertEqual(tree.getroot().findtext("name"), APP_NAME)


class TestWindowShowsDisplayName(UIDragTestCase):
    def test_window_title_is_display_name(self):
        self.assertEqual(self.win.get_title(), APP_NAME)


if __name__ == "__main__":
    unittest.main()
