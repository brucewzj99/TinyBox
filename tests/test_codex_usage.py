import asyncio
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from codex_usage import exchange, usage_lines
from dashboard import Dashboard


class TestCodexUsage(unittest.TestCase):
    def test_uses_codex_bucket_and_labels_actual_windows(self):
        result = {
            "rateLimits": {"primary": {"usedPercent": 99, "windowDurationMins": 15}},
            "rateLimitsByLimitId": {
                "codex": {
                    "primary": {"usedPercent": 38, "windowDurationMins": 300, "resetsAt": 8200},
                    "secondary": {"usedPercent": 28, "windowDurationMins": 10080},
                }
            },
        }
        self.assertEqual(usage_lines(result, 1000), ("5h 62% left", "7d 72% left", "Rst 2h 0m"))

    def test_week_only_and_missing_usage(self):
        result = {"rateLimits": {"primary": {"usedPercent": 0, "windowDurationMins": 10080}}}
        self.assertEqual(usage_lines(result, 1000), ("7d 100% left", "", ""))
        self.assertEqual(usage_lines({}, 1000), ("No quota data", "Check account", ""))

    def test_sends_read_only_rpc_after_handshake(self):
        process = Mock()
        process.stdin.drain = AsyncMock()
        process.stdout.readline = AsyncMock(side_effect=[
            b'{"id": 1, "result": {}}\n',
            b'{"method":"account/rateLimits/updated","params":{}}\n',
            b'{"id": 2, "result": {"rateLimits": {}}}\n',
        ])
        self.assertEqual(asyncio.run(exchange(process)), {"rateLimits": {}})
        sent = [json.loads(call.args[0]) for call in process.stdin.write.call_args_list]
        self.assertEqual([message["method"] for message in sent],
                         ["initialize", "initialized", "account/rateLimits/read"])

    @patch("dashboard.CodexUsage")
    def test_enabled_screen_produces_a_codex_frame(self, usage):
        usage.return_value.lines.return_value = ("5h 62% left", "7d 72% left", "Rst 2h 0m")
        dashboard = Dashboard(settings={"screens": ["clock", "codex"], "auto_rotate": False})
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.packets(),
                         ["H:CODEX", "T:5h 62% left", "U:7d 72% left", "A:Rst 2h 0m", "P:0000"])
