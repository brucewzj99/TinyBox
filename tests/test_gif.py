import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageSequence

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

    def test_matches_original_png_pipeline_pixel_for_pixel(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "transparent.gif"
            image = Image.new("P", (19, 13))
            image.putpalette([255, 0, 255, 0, 255, 0, 250, 130, 45] + [0] * 759)
            for y in range(13):
                for x in range(19):
                    image.putpixel((x, y), (x + y) % 3)
            image.save(source, transparency=0, duration=30)
            frames, delays = convert(source)
            with Image.open(source) as gif:
                for i, frame in enumerate(ImageSequence.Iterator(gif)):
                    frame = frame.convert("RGBA")
                    ratio = max(96 / frame.width, 64 / frame.height)
                    resized = frame.resize((int(frame.width * ratio), int(frame.height * ratio)), Image.Resampling.LANCZOS)
                    left = (resized.width - 96) // 2
                    top = (resized.height - 64) // 2
                    png = Path(directory) / "original.png"
                    resized.crop((left, top, left + 96, top + 64)).save(png)
                    with Image.open(png) as original:
                        expected = bytes((int(round(r / 255 * 7)) << 5) | (int(round(g / 255 * 7)) << 2) | int(round(b / 255 * 3)) for r, g, b in original.convert("RGB").getdata())
                    self.assertEqual(frames[i], expected)
            self.assertEqual(delays, [30])
