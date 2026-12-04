"""UI: Die gespeicherte Fenstergröße wird beim Start wiederhergestellt."""
import unittest

from ui_support import SETTINGS_AVAILABLE, UIDragTestCase  # noqa: E402
from solitude.main import MainWindow  # noqa: E402
from solitude.settings import set_window_size  # noqa: E402


@unittest.skipUnless(SETTINGS_AVAILABLE, "GSettings-Schema nicht verfügbar")
class TestRestoreWindowSize(UIDragTestCase):
    def test_saved_size_is_restored_for_new_window(self):
        settings_obj = self.win._settings
        set_window_size(settings_obj, 960, 720)

        window = MainWindow(self.app)
        try:
            self.assertEqual(window.get_default_size(), (960, 720))
        finally:
            window.destroy()


if __name__ == "__main__":
    unittest.main()
