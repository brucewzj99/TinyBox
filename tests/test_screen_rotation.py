import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from dashboard import Dashboard
from settings import rotation_seconds


class TestScreenRotation(unittest.TestCase):
    def test_global_and_individual_durations(self):
        settings = {"rotation_seconds": 12, "screen_rotation_seconds": {"clock": 5, "gif": 30, "host": 1}}
        self.assertEqual(rotation_seconds(settings, "clock"), 5)
        self.assertEqual(rotation_seconds(settings, "gif"), 30)
        self.assertEqual(rotation_seconds(settings, "host"), 2)
        self.assertEqual(rotation_seconds(settings, "status"), 12)
        self.assertEqual(rotation_seconds({"rotation_seconds": "bad"}, "clock"), 15)
        self.assertEqual(rotation_seconds({"rotation_seconds": 12, "screen_rotation_seconds": {"clock": "nan"}}, "clock"), 12)

    def test_rotation_uses_current_page_duration_and_deadline(self):
        settings = {"screens": ["clock", "gif", "status"], "rotation_seconds": 12,
                    "screen_rotation_seconds": {"clock": 5, "gif": 30},
                    "screen_refresh_seconds": {"clock": 10, "gif": 10}}
        with patch("dashboard.time.monotonic", return_value=100) as now:
            dashboard = Dashboard(settings=settings)
            now.return_value = 104
            self.assertEqual(dashboard.packets()[0], "H:CLOCK")
            self.assertEqual(dashboard.next_refresh_delay(), 1)
            now.return_value = 105
            self.assertEqual(dashboard.packets()[0], "H:GIF")
            now.return_value = 134
            self.assertEqual(dashboard.packets()[0], "H:GIF")
            self.assertEqual(dashboard.next_refresh_delay(), 1)
            now.return_value = 135
            self.assertEqual(dashboard.packets()[0], "H:STATUS")
            self.assertEqual(dashboard.interval, 12)

    def test_manual_navigation_restarts_timer_and_manual_mode_ignores_rotation(self):
        settings = {"screens": ["clock", "gif"], "rotation_seconds": 5,
                    "screen_rotation_seconds": {"gif": 20}}
        with patch("dashboard.time.monotonic", return_value=100) as now:
            dashboard = Dashboard(settings=settings)
            now.return_value = 104
            dashboard.command("PAGE_NEXT")
            now.return_value = 123
            self.assertEqual(dashboard.packets()[0], "H:GIF")
            now.return_value = 124
            self.assertEqual(dashboard.packets()[0], "H:CLOCK")
            manual = Dashboard(settings={**settings, "auto_rotate": False})
            now.return_value = 1000
            self.assertEqual(manual.packets()[0], "H:CLOCK")
