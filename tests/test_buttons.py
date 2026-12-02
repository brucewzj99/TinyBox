import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from dashboard import Dashboard


class TestButtons(unittest.TestCase):
    def test_lock_navigation_and_shortcut_restore(self):
        config = {"screens": ["clock", "status", "gif"], "rotation_seconds": 5,
                  "buttons": {"upper_left": "previous", "upper_right": "next",
                              "lower_left": "lock", "lower_right": "shortcut",
                              "shortcut_screen": "gif", "shortcut_seconds": 10}}
        with patch("dashboard.time.monotonic", return_value=100) as now:
            dashboard = Dashboard(settings=config)
            dashboard.command("BTN_LL")
            now.return_value = 120
            self.assertEqual(dashboard.packets()[0], "H:CLOCK")
            dashboard.command("BTN_UR")
            self.assertEqual(dashboard.page, "status")
            dashboard.command("BTN_LR")
            self.assertEqual(dashboard.page, "gif")
            self.assertLessEqual(dashboard.next_refresh_delay(), 10)
            now.return_value = 130
            dashboard.packets()
            self.assertEqual(dashboard.page, "status")
            self.assertTrue(dashboard.locked)
            dashboard.command("BTN_LL")
            now.return_value = 135
            self.assertEqual(dashboard.packets()[0], "H:GIF")

    def test_manual_shortcut_and_legacy_navigation(self):
        config = {"screens": ["clock", "gif"], "auto_rotate": False}
        dashboard = Dashboard(settings=config)
        dashboard.command("BTN_UR")
        self.assertEqual(dashboard.page, "gif")
        dashboard.command("BTN_UL")
        self.assertEqual(dashboard.page, "clock")
        config["buttons"] = {"lower_right": "shortcut", "shortcut_screen": "gif"}
        with patch("dashboard.time.monotonic", return_value=10) as now:
            dashboard.command("BTN_LR")
            self.assertEqual(dashboard.page, "gif")
            now.return_value = 20
            dashboard.packets()
            self.assertEqual(dashboard.page, "clock")

    def test_global_battery_hides_presets_and_custom_layouts(self):
        dashboard = Dashboard(settings={"screens": ["clock", "mix", "gif"], "show_battery": False,
            "auto_rotate": False, "layouts": {"mix": {"layout": "horizontal", "widgets": ["clock", "clock"]}}})
        self.assertEqual(dashboard.packets()[0], "H:W2F0CLOCK")
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.packets()[0], "H:W2H0CLCL")
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.packets()[0], "H:GIF")
