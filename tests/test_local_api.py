import http.client
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from tinybox import create_server


class TestLocalAPI(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.dashboard = Mock()
        self.dashboard.packets.return_value = ["H:CLOCK", "T:12:00", "U:", "A:", "P:0000"]
        self.dashboard.next_refresh_delay.return_value = 2.5
        with patch("tinybox.ROOT", self.root):
            self.server = create_server(self.dashboard, port=0)
        self.addCleanup(self.server.server_close)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.key = (self.root / ".bridge-key").read_text()

    def request(self, method, path, body=None, key=None):
        headers = {}
        if key is not None:
            headers["Authorization"] = "Bearer " + key
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_requires_authentication_before_read_or_command(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.request("GET", "/packets")[0], 401)
        self.assertEqual(self.request("POST", "/command", '{"command":"NEXT"}', key="wrong")[0], 401)
        self.dashboard.packets.assert_not_called()
        self.dashboard.command.assert_not_called()

    def test_authenticated_reads_and_commands(self):
        self.assertEqual(self.request("GET", "/packets", key=self.key), (200, {"packets": self.dashboard.packets.return_value, "next_poll_ms": 2500}))
        self.assertEqual(self.request("POST", "/command", '{"command":"PAGE_NEXT"}', key=self.key), (200, {"ok": True}))
        self.dashboard.command.assert_called_once_with("PAGE_NEXT")

    def test_rejects_invalid_oversized_and_unknown_commands(self):
        for body in ("", "not-json", "[]", '{"command":"unknown"}', "x" * 257):
            with self.subTest(body=body[:30]):
                self.assertEqual(self.request("POST", "/command", body, key=self.key)[0], 400)
        self.dashboard.command.assert_not_called()
        self.assertEqual(self.request("GET", "/unknown", key=self.key)[0], 404)

    def test_poll_delay_is_bounded(self):
        for value, expected in [(0, 1000), (30, 25000)]:
            self.dashboard.next_refresh_delay.return_value = value
            self.assertEqual(self.request("GET", "/packets", key=self.key)[1]["next_poll_ms"], expected)
