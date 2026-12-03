import asyncio
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import unittest

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
sys.path.insert(0, str(root / "desktop"))
from serial_bridge import find_port, identify, read_commands, send_frames


class FakePort:
    def __init__(self, chunks=()):
        self.chunks = list(chunks)
        self.writes = []

    def write(self, data):
        self.writes.append(data)
        return len(data)

    def readline(self, size):
        if self.chunks:
            return self.chunks.pop(0)
        time.sleep(0.01)
        return b""


class TestSerialBridge(unittest.IsolatedAsyncioTestCase):
    def test_discovery_requires_unambiguous_tinyzero(self):
        tiny = SimpleNamespace(device="COM3", vid=0x03EB, pid=0x8009)
        other = SimpleNamespace(device="COM4", vid=123, pid=456)
        self.assertEqual(find_port([other, tiny]), "COM3")
        self.assertIsNone(find_port([other]))
        with self.assertRaises(RuntimeError):
            find_port([tiny, SimpleNamespace(device="COM5", vid=tiny.vid, pid=tiny.pid)])

    def test_handshake_accepts_fragmented_response(self):
        port = FakePort([b"boot message\r\n", b"TINYBOX:", b"USB:1\r\n"])
        identify(port)
        self.assertEqual(port.writes, [b"HELLO:TINYBOX\n"])

    async def test_fragmented_buttons_and_overlong_lines(self):
        port = FakePort([b"BTN_", b"UL\r\nFRAME_OK\r\n", b"X" * 65, b"BTN_UR\n", b"BTN_LR\n"])
        queue = asyncio.Queue()
        task = asyncio.create_task(read_commands(port, queue))
        try:
            first = await asyncio.wait_for(queue.get(), 2)
            second = await asyncio.wait_for(queue.get(), 2)
            self.assertEqual([first[0], second[0]], ["BTN_UL", "BTN_LR"])
            self.assertTrue(queue.empty())
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_sends_newline_framed_packets(self):
        class Dashboard:
            def packets(self):
                return ["H:SPOTIFY", "T:Song", "U:", "A:Artist", "P:1021"]

            def next_refresh_delay(self, settings):
                return 30

        port = FakePort()
        task = asyncio.create_task(send_frames(port, Dashboard(), {}, asyncio.Event(), False))
        try:
            for _ in range(100):
                if len(port.writes) == 5:
                    break
                await asyncio.sleep(0.01)
            self.assertEqual(port.writes, [b"H:SPOTIFY\n", b"T:Song\n", b"U:\n", b"A:Artist\n", b"P:1021\n"])
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
