import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from extra_screens import claude_status, weather_forecast


class ExtraScreensTests(unittest.TestCase):
    @patch("extra_screens.urlopen")
    def test_weather_formats_current_and_daily_forecast(self, open_url):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "current": {"temperature_2m": 29},
            "daily": {"temperature_2m_max": [32], "temperature_2m_min": [25],
                      "precipitation_probability_max": [70]},
        }).encode()
        open_url.return_value = response
        self.assertEqual(weather_forecast(1.35, 103.82), ("Now 29 C", "Hi 32 Lo 25", "Rain 70%"))

    @patch("extra_screens.local_agents", return_value=("Codex: 1", "Claude: 2", "Local processes"))
    def test_claude_feed_uses_current_data_and_expires(self, agents):
        with TemporaryDirectory() as directory, patch("extra_screens.ROOT", Path(directory)):
            path = Path(directory) / "claude-status.json"
            with patch("extra_screens.time.time", return_value=1000):
                self.assertEqual(claude_status(), ("Claude: 2", "Usage unknown", "Local processes"))
                path.write_text(json.dumps({"updated_at": 999, "title": "5h 70% left", "detail": "Reset 2h"}))
                self.assertEqual(claude_status(), ("Claude: 2", "5h 70% left", "Reset 2h"))
                path.write_text(json.dumps({"updated_at": 800, "title": "stale"}))
                self.assertEqual(claude_status(), ("Claude: 2", "Usage unknown", "Local processes"))
