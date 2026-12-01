import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from dashboard import Dashboard, frame, spotify_frame

class TestDashboard(unittest.TestCase):
    def test_frame_bounds(self):
        p=frame("LONG HEADER STRING","你好"+("a"*90),progress=500)
        self.assertEqual(len(p),5)
        self.assertTrue(all(len(x.encode("ascii"))<=20 for x in p))
        self.assertEqual(p[-1],"P:0100")
    def test_spotify_progress(self):
        p=spotify_frame({"is_playing":True,"progress_ms":500,"item":{"name":"Test","artists":[{"name":"Artist"}],"duration_ms":1000}})
        self.assertEqual(p,["H:SPOTIFY","T:Test","U:","A:Artist","P:1050"])
    def test_navigation(self):
        d=Dashboard(settings={"screens":["clock","spotify","host"],"auto_rotate":False})
        self.assertEqual(d.page,"clock")
        d.command("PAGE_NEXT");self.assertEqual(d.page,"host")
        d.command("PAGE_PREV");self.assertEqual(d.page,"clock")
        self.assertEqual(d.packets()[0],"H:CLOCK")
    def test_invalid_command(self):
        with self.assertRaises(ValueError):Dashboard(settings={}).command("invalid")
if __name__=="__main__":unittest.main()
