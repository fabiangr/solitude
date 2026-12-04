"""UI: Beim Schließen wird die aktuelle Fenstergröße gesichert."""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.settings import get_window_size, load_settings  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestSaveWindowSizeOnClose(UIDragTestCase):
    def test_closing_window_saves_current_size(self):
        settings_obj = self.win._settings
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
            await_gsettings(lambda: get_window_size(settings_obj) == captured[0]),
            msg=(
                f"Gespeicherte Größe {get_window_size(settings_obj)} "
                f"statt {captured[0]}; frisches Settings-Objekt liest "
                f"{get_window_size(load_settings())}"
            ),
        )


if __name__ == "__main__":
    unittest.main()
