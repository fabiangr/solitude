# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fenster: Größen merken und Mindestgröße erzwingen.

Beim Schließen wird die aktuelle Fenstergröße gesichert und beim Start
wiederhergestellt; unter die Mindestgröße (800×600) wird das Fenster
nicht verkleinert — dort liegt die Spielbarkeitsgrenze.
"""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.board_layout import MIN_WINDOW_HEIGHT, MIN_WINDOW_WIDTH  # noqa: E402
from solitude.main import MainWindow  # noqa: E402
from solitude.settings import Preferences  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class WindowSizePersistence(UIDragTestCase):
    def should_keep_the_minimum_window_size(self):
        # given: ein Fenster der Anwendung
        # when: versucht wird, es auf 400×300 zu verkleinern
        self.win.set_default_size(400, 300)
        self._pump(250)

        # then: es bleibt mindestens 800×600
        self.assertGreaterEqual(self.win.get_width(), MIN_WINDOW_WIDTH)
        self.assertGreaterEqual(self.win.get_height(), MIN_WINDOW_HEIGHT)
        self._assert_board_in_viewport()

    def should_save_the_window_size_on_close(self):
        # given: ein Fenster, das auf 1024×768 gebracht wurde
        prefs = self.win._prefs
        self.win.set_default_size(1024, 768)
        self._pump(150)

        # when: das Fenster geschlossen wird (die Größe exakt im
        # close-request-Zyklus erfassen — der Listener läuft umgekehrter
        # Verbindungsreihenfolge unmittelbar vor dem App-Handler in
        # derselben Emission)
        captured = []
        self.win.connect(
            "close-request",
            lambda *a: (
                captured.append((self.win.get_width(), self.win.get_height())),
                False,
            )[1],
        )
        self.win.close()
        self._pump(150)
        self.win = None  # bereits geschlossen — tearDown muss nichts mehr tun

        # then: die erfasste Größe ist gespeichert
        self.assertTrue(
            captured, msg="close-request wurde beim Schließen nicht ausgelöst"
        )
        self.assertTrue(
            await_gsettings(lambda: prefs.window_size == captured[0]),
            msg=(
                f"Gespeicherte Größe {prefs.window_size} "
                f"statt {captured[0]}; frisches Preferences-Objekt liest "
                f"{Preferences.load().window_size}"
            ),
        )

    def should_restore_the_saved_window_size_for_new_windows(self):
        # given: eine gespeicherte Fenstergröße von 960×720
        prefs = self.win._prefs
        prefs.save_window_size(960, 720)
        self.assertTrue(await_gsettings(
            lambda: prefs.window_size == (960, 720)
        ))

        # when: ein neues Fenster erzeugt wird
        window = MainWindow(self.app)
        try:
            # then: es startet mit der gespeicherten Größe
            self.assertEqual(window.get_default_size(), (960, 720))
        finally:
            window.destroy()
