"""UI: Die Einstellung 'animate-moves' steuert die Gleit-Dauer live."""
import unittest

from ui_support import (  # noqa: E402
    SETTINGS_AVAILABLE,
    UIDragTestCase,
    await_gsettings,
)
from solitude.drag import DROP_GLIDE_SPEED_PX_S  # noqa: E402
from solitude.main import MainWindow  # noqa: E402
from solitude.settings import KEY_ANIMATE_MOVES  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestGlideAnimationSetting(UIDragTestCase):
    def test_setting_controls_glide_duration_live(self):
        settings_obj = self.win._prefs.settings
        original = settings_obj.get_boolean(KEY_ANIMATE_MOVES)
        window = MainWindow(self.app)  # frisches Fenster ohne Test-Override
        try:
            settings_obj.set_boolean(KEY_ANIMATE_MOVES, False)
            self.assertTrue(await_gsettings(lambda: window.drag.speed == 0))

            settings_obj.set_boolean(KEY_ANIMATE_MOVES, True)
            self.assertTrue(await_gsettings(
                lambda: window.drag.speed == DROP_GLIDE_SPEED_PX_S
            ))
        finally:
            window.destroy()
            settings_obj.set_boolean(KEY_ANIMATE_MOVES, original)  # zurücksetzen


if __name__ == "__main__":
    unittest.main()
