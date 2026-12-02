import asyncio
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from codex_usage import CodexUsage, codex_executable, exchange, read_limits, usage_lines
from dashboard import Dashboard


class TestCodexUsage(unittest.TestCase):
    @patch("codex_usage.env_value", return_value="")
    @patch("codex_usage.shutil.which")
    def test_windows_uses_installer_directory_as_path_fallback(self, which, env):
        directory = os.path.join("user-app-data", "Programs", "OpenAI", "Codex", "bin")
        path = os.path.join(directory, "codex.exe")
        which.side_effect = [None, path]
        with patch("codex_usage.sys.platform", "win32"), patch.dict(os.environ, {"LOCALAPPDATA": "user-app-data"}):
            self.assertEqual(codex_executable(), path)
        which.assert_called_with("codex", path=directory)

    @unittest.skipUnless(sys.platform == "win32", "Windows npm launcher")
    def test_reads_quota_through_cmd_launcher_on_windows(self):
        with TemporaryDirectory(prefix="tinybox cli ") as directory:
            root = Path(directory)
            server = root / "server.py"
            server.write_text(
                "import json, sys\n"
                "for line in sys.stdin:\n"
                "    request = json.loads(line)\n"
                "    if request.get('id') == 1:\n"
                "        print(json.dumps({'id': 1, 'result': {}}), flush=True)\n"
                "    if request.get('id') == 2:\n"
                "        print(json.dumps({'id': 2, 'result': {'rateLimits': {}}}), flush=True)\n"
                "        break\n",
                encoding="utf-8",
            )
            launcher = root / "codex.cmd"
            launcher.write_text(f'@echo off\n"{sys.executable}" "{server}" %*\n', encoding="utf-8")
            with patch("codex_usage.env_value", return_value=""), patch.dict(os.environ, {"PATH": str(root) + os.pathsep + os.environ["PATH"]}):
                binary = codex_executable()
                self.assertEqual(Path(binary), launcher)
                self.assertEqual(asyncio.run(read_limits(binary)), {"rateLimits": {}})

    @patch("codex_usage.ThreadPoolExecutor")
    def test_refresh_respects_automatic_interval_and_does_not_queue_while_running(self, executor):
        usage = CodexUsage(5)
        job = executor.return_value.submit.return_value
        job.done.return_value = False
        with patch("codex_usage.time.monotonic", return_value=100):
            usage.lines()
            self.assertEqual(usage.next_check, 130)
            usage.request_refresh()
            self.assertEqual(usage.next_check, 130)
        job.done.return_value = True
        with patch("codex_usage.time.monotonic", return_value=101):
            usage.request_refresh()
            usage.lines()
            self.assertEqual(usage.next_check, 131)
        self.assertEqual(executor.return_value.submit.call_count, 2)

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
        dashboard = Dashboard(settings={"screens": ["clock", "codex"], "auto_rotate": False, "codex": {"refresh_seconds": 45}})
        usage.assert_called_once_with(45)
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.packets(),
                         ["H:CODEX", "T:5h 62% left", "U:7d 72% left", "A:Rst 2h 0m", "P:0000"])
        dashboard.command("REFRESH")
        usage.return_value.request_refresh.assert_called_once()
