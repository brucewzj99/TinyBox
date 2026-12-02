import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "firmware"))
sys.path.insert(0, str(ROOT / "backend"))
from convert_gif import convert, rgb332, write_header
from dashboard import Dashboard
from settings import screen_refresh_seconds


class TestGif(unittest.TestCase):
    def test_opt_in_and_navigation(self):
        self.assertNotIn("gif", Dashboard(settings={}).pages)
        dashboard = Dashboard(settings={"screens": ["clock", "gif", "status"], "auto_rotate": False})
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.packets(), ["H:GIF", "T:Animation", "U:On TinyScreen", "A:", "P:0000"])
        self.assertEqual(screen_refresh_seconds({}, "gif"), 3)
        dashboard.command("PAGE_NEXT")
        self.assertEqual(dashboard.page, "status")

    def test_rgb332_and_sampling(self):
        self.assertEqual([rgb332(255, 0, 0), rgb332(0, 255, 0), rgb332(0, 0, 255)], [224, 28, 3])
        with TemporaryDirectory() as directory:
            source = Path(directory) / "test.gif"
            images = [Image.new("RGB", (12, 8), color) for color in ("red", "green", "blue", "white")]
            images[0].save(source, save_all=True, append_images=images[1:], duration=[80, 90, 100, 110], loop=0)
            frames, delays = convert(source, 2)
            self.assertEqual(delays, [170, 210])
            self.assertEqual(frames, [bytes([224]) * 6144, bytes([3]) * 6144])
            output = Path(directory) / "GifFrames.h"
            write_header(output, frames, delays)
            self.assertIn("gifDurations[] = {170, 210}", output.read_text())
            self.assertIn("gifFrames[][6144]", output.read_text())
            with self.assertRaises(ValueError):
                convert(source, 17)

    def test_rejects_non_gif(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "image.png"
            Image.new("RGB", (4, 4)).save(source)
            with self.assertRaises(ValueError):
                convert(source)
