import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from extra_screens import read_recent_status
from dashboard import Dashboard


class TestStatusFeed(unittest.TestCase):
    def test_missing_invalid_and_expired_status(self):
        with TemporaryDirectory() as directory, patch("extra_screens.time.time", return_value=1000):
            path = Path(directory) / "status.json"
            self.assertIsNone(read_recent_status(path))
            for data in ("bad json", "[]", "{}", '{"updated_at": 1001}', '{"updated_at": 879}', '{"updated_at": "nan"}'):
                with self.subTest(data=data):
                    path.write_text(data, encoding="utf-8")
                    self.assertIsNone(read_recent_status(path))
            path.write_text(json.dumps({"updated_at": 880, "title": "Ready"}), encoding="utf-8-sig")
            self.assertEqual(read_recent_status(path)["title"], "Ready")

    def test_dashboard_uses_fresh_status(self):
        with TemporaryDirectory() as directory, patch("dashboard.ROOT", Path(directory)), patch("extra_screens.time.time", return_value=1000):
            dashboard = Dashboard(settings={"screens": ["status"], "auto_rotate": False})
            self.assertEqual(dashboard.packets()[1], "T:TinyBox online")
            (Path(directory) / "status.json").write_text('{"updated_at":999,"title":"Ready"}', encoding="utf-8")
            self.assertEqual(dashboard.packets()[1], "T:Ready")
