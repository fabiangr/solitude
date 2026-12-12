# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Einstellungen: Dialog, Bindung und Fallback-Defaults.

Der Präferenzen-Dialog zeigt die beiden Schalter an GSettings gebunden;
ohne installiertes Schema gelten die Defaults, Lese- und Schreibzugriffe
sind wirkungslos (Null-Object).
"""
import unittest

from gi.repository import Adw  # noqa: E402  (ui_support lädt die Bindings)

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_condition,
    await_gsettings,
)
from solitude.settings import (  # noqa: E402
    DEFAULTS,
    KEY_ANIMATE_MOVES,
    KEY_CONFIRM_NEW_GAME,
    KEY_WINDOW_SIZE,
    Preferences,
)


class DefaultsFallback(unittest.TestCase):
    def should_fall_back_to_defaults_for_booleans(self):
        # given: ein Preferences-Objekt ohne Settings-Objekt
        prefs = Preferences(None)

        # then: die Booleans liefern die Schema-Defaults
        self.assertTrue(prefs.animate_moves)
        self.assertTrue(prefs.confirm_new_game)

    def should_fall_back_to_default_window_size(self):
        # given: ein Preferences-Objekt ohne Settings-Objekt
        prefs = Preferences(None)

        # then: die Fenstergröße liefert das Default
        self.assertEqual(prefs.window_size, DEFAULTS[KEY_WINDOW_SIZE])

    def should_ignore_saving_without_settings(self):
        # given: ein Preferences-Objekt ohne Settings-Objekt
        prefs = Preferences(None)

        # when: eine Fenstergröße gespeichert wird
        prefs.save_window_size(1234, 5678)  # darf nicht werfen

        # then: geschieht nichts — es gibt nichts zu prüfen


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class PreferencesDialog(UIDragTestCase):
    def should_open_the_preferences_dialog_with_both_rows(self):
        # given: das Hauptfenster
        # when: der Präferenzen-Dialog geöffnet wird
        self.win.show_preferences()  # synchron: Dialog und Zeilen existieren sofort
        dialog = self.win._preferences_dialog
        self.assertIsInstance(dialog, Adw.PreferencesDialog)

        # then: beide Verhaltens-Schalter sind vorhanden
        self.assertEqual(
            set(self.win._preference_rows),
            {KEY_ANIMATE_MOVES, KEY_CONFIRM_NEW_GAME},
        )

        # und der Dialog schließt sauber (nach der Schließen-Animation)
        dialog.close()
        self.assertTrue(await_condition(
            lambda: self.win._preferences_dialog is None, timeout_ms=2000
        ))

    def should_bind_switch_rows_to_settings(self):
        # given: ein geöffneter Präferenzen-Dialog
        settings_obj = self.win._prefs.settings
        self.win.show_preferences()
        rows = self.win._preference_rows

        # then: beide Schalter zeigen den aktuellen Einstellungsstand
        self.assertEqual(
            rows[KEY_ANIMATE_MOVES].get_active(),
            settings_obj.get_boolean(KEY_ANIMATE_MOVES),
        )
        self.assertEqual(
            rows[KEY_CONFIRM_NEW_GAME].get_active(),
            settings_obj.get_boolean(KEY_CONFIRM_NEW_GAME),
        )
        self.win._preferences_dialog.close()

    def should_persist_row_toggles_to_settings(self):
        # given: ein geöffneter Präferenzen-Dialog und der Original-Stand
        settings_obj = self.win._prefs.settings
        self.win.show_preferences()
        row = self.win._preference_rows[KEY_ANIMATE_MOVES]
        original = settings_obj.get_boolean(KEY_ANIMATE_MOVES)

        # when: der Schalter umgeschaltet wird
        row.set_active(not original)
        persisted = await_gsettings(
            lambda: settings_obj.get_boolean(KEY_ANIMATE_MOVES) == (not original)
        )

        # then: die Einstellung folgt — und nach dem Zurücksetzen wieder auch
        self.assertTrue(persisted)
        row.set_active(original)  # Zustand zurücksetzen
        self.assertTrue(await_gsettings(
            lambda: settings_obj.get_boolean(KEY_ANIMATE_MOVES) == original
        ))
        self.win._preferences_dialog.close()
