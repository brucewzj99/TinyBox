import sys
from pathlib import Path
from threading import Event
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from dashboard import Dashboard, spotify_for_startup
from layouts import configured_layouts, enabled_widgets
from extra_screens import Weather


class TestLayouts(unittest.TestCase):
    def test_validation_and_legacy_presets(self):
        settings = {"screens": ["clock", "my_page", "bad", "gif_split", "duplicate"],
                    "layouts": {"clock": {"layout": "full", "widgets": ["cpu"]},
                                "my_page": {"layout": "horizontal", "widgets": ["clock", "weather"]},
                                "bad": {"layout": "vertical", "widgets": ["ram"]},
                                "gif_split": {"layout": "vertical", "widgets": ["gif", "ram"]},
                                "duplicate": {"layout": "horizontal", "widgets": ["spotify", "spotify"]}}}
        self.assertEqual(set(configured_layouts(settings)), {"my_page"})
        self.assertEqual(enabled_widgets(settings), {"clock", "weather"})
        dashboard = Dashboard(settings=settings)
        self.assertEqual(dashboard.pages, ["clock", "my_page"])

    @patch("dashboard.Weather")
    def test_custom_layout_uses_existing_five_packet_envelope(self, weather):
        weather.return_value.lines.return_value = ("Now 29 C", "Hi 32 Lo 25", "Rain 70%")
        weather.return_value.icon = 2
        weather.return_value.condition = 2
        settings = {"screens": ["mix"], "layouts": {"mix": {"layout": "horizontal", "widgets": ["clock", "weather"], "show_battery": False}},
                    "screen_rotation_seconds": {"mix": 9}, "screen_refresh_seconds": {"clock": 1, "weather": 10}}
        dashboard = Dashboard(settings=settings)
        packets = dashboard.packets()
        self.assertEqual(packets[0], "H:W2H0CLWE")
        self.assertEqual(packets[2], "U:29 C")
        self.assertTrue(packets[3].endswith("|2H32L25"))
        self.assertTrue(all(len(p.encode("ascii")) <= 20 for p in packets))
        self.assertEqual(len(packets), 5)
        self.assertEqual(dashboard.interval, 9)
        self.assertLessEqual(dashboard.next_refresh_delay(), 1)
        dashboard.command("REFRESH")
        weather.return_value.request_refresh.assert_called_once()

    @patch("dashboard.spotify_auth")
    @patch("dashboard.spotify_client_id", return_value="example")
    def test_spotify_detected_in_custom_layout(self, client_id, auth):
        settings = {"screens": ["mix"], "layouts": {"mix": {"layout": "vertical", "widgets": ["spotify", "clock"]}}}
        self.assertIs(spotify_for_startup(None, settings), auth.return_value)
        dashboard = Dashboard(settings=settings)
        self.assertEqual(dashboard.packets()[0], "H:W2V1SPCL")
        self.assertEqual(dashboard.packets()[1], "T:Not connected")

    def test_full_layout_alias_and_battery(self):
        settings = {"screens": ["work"], "layouts": {"work": {"layout": "full", "widgets": ["clock"], "show_battery": False}}}
        self.assertEqual(Dashboard(settings=settings).packets()[0], "H:W2F0CLOCK")

    @patch("dashboard.Weather")
    def test_prefetch_starts_even_when_weather_hidden(self, weather):
        ready = Event()
        weather.return_value.lines.side_effect = lambda: ready.set()
        dashboard = Dashboard(settings={"screens": ["clock", "weather"]})
        try:
            dashboard.start_background()
            self.assertTrue(ready.wait(2))
            self.assertEqual(dashboard.page, "clock")
        finally:
            dashboard.close()

    @patch("extra_screens.ThreadPoolExecutor")
    def test_weather_retains_last_good_data_and_retries(self, executor):
        weather = Weather({})
        future = executor.return_value.submit.return_value
        future.done.return_value = False
        with patch("extra_screens.time.monotonic", return_value=100):
            self.assertEqual(weather.lines()[0], "Loading...")
        future.done.return_value = True
        future.result.return_value = ("Now 29 C", "Hi 32 Lo 25", "Rain 70%", 2)
        with patch("extra_screens.time.monotonic", return_value=101):
            self.assertEqual(weather.lines()[0], "Now 29 C")
            self.assertEqual(weather.icon, 2)
            weather.request_refresh()
            weather.lines()
        future.result.side_effect = OSError("offline")
        with patch("extra_screens.time.monotonic", return_value=102):
            self.assertEqual(weather.lines()[2], "Rain 70%*")
            self.assertEqual(weather.next_check, 162)
