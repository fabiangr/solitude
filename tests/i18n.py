# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Internationalisierung: englische Quelle, deutsche Übersetzung, Fallback.

Quellsprache der Texte ist Englisch (die gettext-``msgids``). Damit ist
Englisch automatisch der Fallback für alle Sprachen ohne eigenen Katalog.
Deutsch liegt als ``po/de.po`` vor; die Kataloge werden beim Start aus dem
Checkout per ``msgfmt`` kompiliert (siehe ``solitude.i18n``).
"""
import unittest
from pathlib import Path

import helpers  # noqa: F401  (legt src/ auf den Importpfad)
from solitude import i18n

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GERMAN_AVAILABLE = i18n.available("de")


class Fallback(unittest.TestCase):
    def should_fall_back_to_english_for_unsupported_languages(self):
        # given: ein nicht unterstützter Sprachcode
        catalog = i18n.catalog(["fr"])

        # then: liefert gettext den englischen Quelltext (msgid)
        self.assertEqual(catalog.gettext("New Game"), "New Game")

    def should_use_english_source_strings(self):
        # given: der englische Katalog (Quellsprache, kein eigener .po)
        catalog = i18n.catalog(["en"])

        # then: die Texte bleiben unverändert englisch
        self.assertEqual(catalog.gettext("Preferences"), "Preferences")


@unittest.skipUnless(GERMAN_AVAILABLE, "gettext-Katalog (de) nicht verfügbar")
class GermanCatalog(unittest.TestCase):
    def should_translate_ui_strings_to_german(self):
        # given: der deutsche Katalog
        catalog = i18n.catalog(["de"])

        # then: die Bedienoberfläche erscheint auf Deutsch
        self.assertEqual(catalog.gettext("New Game"), "Neues Spiel")
        self.assertEqual(catalog.gettext("Yes"), "Ja")

    def should_translate_card_names_with_reordered_placeholders(self):
        # given: der deutsche Katalog
        catalog = i18n.catalog(["de"])

        # when: eine Karte beschriftet wird (deutsche Stellung: „Herz Ass“)
        name = catalog.gettext("%(rank)s of %(suit)s") % {
            "rank": catalog.gettext("Ace"),
            "suit": catalog.gettext("Hearts"),
        }

        # then: steht die Farbe vor dem Rang
        self.assertEqual(name, "Herz Ass")

    def should_compile_the_catalog_from_the_checkout(self):
        # given: der Start aus dem Checkout (po/ vorhanden)
        directory = i18n.locale_directory()

        # then: liegt dort ein kompilierter deutscher Katalog
        self.assertIsNotNone(directory)
        mo = directory / "de" / "LC_MESSAGES" / f"{i18n.GETTEXT_PACKAGE}.mo"
        self.assertTrue(mo.is_file())


class CatalogConfig(unittest.TestCase):
    def should_list_german_in_linguas(self):
        # given: die Liste der Übersetzungssprachen
        linguas = (PROJECT_ROOT / "po" / "LINGUAS").read_text(encoding="utf-8")
        languages = [
            line.strip()
            for line in linguas.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]

        # then: ist Deutsch eingetragen
        self.assertIn("de", languages)

    def should_list_sources_with_visible_text_in_potfiles(self):
        # given: die Quelldateiliste für den Pot-Katalog
        potfiles = (PROJECT_ROOT / "po" / "POTFILES.in").read_text(
            encoding="utf-8"
        )

        # then: sind die Module mit sichtbaren Texten enthalten
        self.assertIn("src/solitude/main.py", potfiles)
        self.assertIn("src/solitude/board_view.py", potfiles)
