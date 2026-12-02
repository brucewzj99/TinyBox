import asyncio
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from bridge import is_display, handle_buttons


class TestDesktopBridge(unittest.IsolatedAsyncioTestCase):
    def test_discovery_matches_name_or_selected_address(self):
        device = SimpleNamespace(address="AA:BB:CC:DD:EE:FF", name="BlueNRG")
        for name in ("TinyBox-12345678", "BlueNRG", None):
            self.assertTrue(is_display(device, SimpleNamespace(local_name=name), None))
        self.assertFalse(is_display(device, SimpleNamespace(local_name="Other"), None))
        self.assertTrue(is_display(device, SimpleNamespace(local_name="Other"), "aa:bb:cc:dd:ee:ff"))
        self.assertFalse(is_display(device, SimpleNamespace(local_name="BlueNRG"), "00:00:00:00:00:00"))

    async def test_expired_button_is_skipped_and_valid_button_refreshes(self):
        dashboard = Mock()
        queue = asyncio.Queue()
        refresh = asyncio.Event()
        await queue.put(("NEXT", time.monotonic() - 1))
        await queue.put(("PAGE_NEXT", time.monotonic() + 5))
        task = asyncio.create_task(handle_buttons(dashboard, queue, refresh))
        try:
            await asyncio.wait_for(refresh.wait(), timeout=3)
            dashboard.command.assert_called_once_with("PAGE_NEXT")
        finally:
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
