"""UI: Beim Schließen wird die aktuelle Fenstergröße gesichert."""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.settings import Preferences  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestSaveWindowSizeOnClose(UIDragTestCase):
    def test_closing_window_saves_current_size(self):
        prefs = self.win._prefs
        self.win.set_default_size(1024, 768)
        self._pump(150)

        # Größe exakt im close-request-Zyklus erfassen: Der Listener läuft
        # (umgekehrte Verbindungsreihenfolge) unmittelbar vor dem App-Handler
        # in derselben Emission — der Handler speichert exakt diesen Stand,
        # egal wann GTK die Resize-Anwendung tatsächlich abschließt.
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


if __name__ == "__main__":
    unittest.main()
