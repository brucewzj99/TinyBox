import sys
from tempfile import TemporaryDirectory
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from dashboard import Dashboard, SpotifyCommandTimeout, frame, spotify_for_startup, spotify_frame

class TestDashboard(unittest.TestCase):
    def test_default_pages_include_all_screens_and_skip_unconfigured_spotify(self):
        with_spotify = Dashboard(spotify=Mock(), settings={})
        self.assertEqual(with_spotify.pages, ["clock", "host", "spotify", "codex", "claude", "agents", "weather", "status"])
        self.assertEqual(Dashboard(settings={}).pages, ["clock", "host", "codex", "claude", "agents", "weather", "status"])

    def test_frame_bounds(self):
        p=frame("LONG HEADER STRING","你好"+("a"*90),progress=500)
        self.assertEqual(len(p),5)
        self.assertTrue(all(len(x.encode("ascii"))<=20 for x in p))
        self.assertEqual(p[-1],"P:0100")
    def test_spotify_progress(self):
        p=spotify_frame({"is_playing":True,"progress_ms":500,"item":{"name":"Test","artists":[{"name":"Artist"}],"duration_ms":1000}})
        self.assertEqual(p,["H:SPOTIFY","T:Test","U:","A:Artist","P:1050"])

    def test_spotify_only_advances_playing_progress_between_reads(self):
        state = {"is_playing": True, "progress_ms": 1000, "item": {"duration_ms": 10000}}
        self.assertEqual(spotify_frame(state, elapsed=2)[-1], "P:1030")
        state["is_playing"] = False
        self.assertEqual(spotify_frame(state, elapsed=2)[-1], "P:0010")

    def test_slideshow_allows_two_second_rotation(self):
        dashboard = Dashboard(settings={"screens": ["clock", "host"], "rotation_seconds": 2})
        self.assertEqual(dashboard.interval, 2)

    def test_screen_refresh_does_not_delay_slide_rotation(self):
        dashboard = Dashboard(settings={"screens": ["clock", "host"], "rotation_seconds": 5})
        settings = {"screen_refresh_seconds": {"clock": 10}}
        with patch("dashboard.time.monotonic", return_value=dashboard.changed + 4):
            self.assertAlmostEqual(dashboard.next_refresh_delay(settings), 1)

    def test_navigation(self):
        d=Dashboard(settings={"screens":["clock","spotify","host"],"auto_rotate":False})
        self.assertEqual(d.page,"clock")
        d.command("PAGE_NEXT");self.assertEqual(d.page,"host")
        d.command("PAGE_PREV");self.assertEqual(d.page,"clock")
        self.assertEqual(d.packets()[0],"H:CLOCK")
    def test_invalid_command(self):
        with self.assertRaises(ValueError):Dashboard(settings={}).command("invalid")


class TestSpotifyWorker(unittest.TestCase):
    def setUp(self):
        self.spotify = Mock(requests_timeout=8)
        self.spotify.current_playback.return_value = {"is_playing": True, "item": {"name": "Song"}}
        self.dashboard = Dashboard(self.spotify, {"screens": ["spotify", "clock"], "auto_rotate": False})
        self.addCleanup(self.dashboard.spotify_worker.shutdown, wait=True)
        self.started = Event()
        self.resume = Event()
        self.addCleanup(self.resume.set)

    def slow_playback(self):
        self.started.set()
        self.resume.wait(2)
        return {"is_playing": True, "item": {"name": "Song"}}

    def test_slow_fetch_allows_page_navigation_and_display_updates(self):
        self.spotify.current_playback.side_effect = self.slow_playback
        self.assertEqual(self.dashboard.packets()[1], "T:Loading...")
        self.assertTrue(self.started.wait(1))
        self.dashboard.command("PAGE_NEXT")
        self.assertEqual(self.dashboard.packets()[0], "H:CLOCK")
        self.resume.set()
        self.dashboard.refresh_future.result(timeout=1)
        self.dashboard.command("PAGE_PREV")
        self.assertEqual(self.dashboard.packets()[1], "T:Song")

    def test_queued_command_expires_while_refresh_is_running(self):
        self.spotify.current_playback.side_effect = self.slow_playback
        self.dashboard.packets()
        self.assertTrue(self.started.wait(1))
        with patch("dashboard.SPOTIFY_COMMAND_TIMEOUT", .05):
            with self.assertRaisesRegex(SpotifyCommandTimeout, "before execution"):
                self.dashboard.command("NEXT")
        self.assertTrue(self.dashboard.command_future.cancelled())
        self.resume.set()
        self.dashboard.refresh_future.result(timeout=1)
        self.spotify.next_track.assert_not_called()

    def test_toggle_does_not_send_a_late_playback_write(self):
        self.spotify.current_playback.side_effect = self.slow_playback
        with patch("dashboard.SPOTIFY_COMMAND_TIMEOUT", .2):
            with self.assertRaisesRegex(SpotifyCommandTimeout, "result unknown"):
                self.dashboard.command("TOGGLE")
        self.assertTrue(self.started.is_set())
        self.resume.set()
        with self.assertRaises(SpotifyCommandTimeout):
            self.dashboard.command_future.result(timeout=1)
        self.spotify.pause_playback.assert_not_called()
        self.spotify.start_playback.assert_not_called()

    def test_toggle_applies_one_write_and_preserves_request_timeout(self):
        self.dashboard.command("TOGGLE")
        self.spotify.current_playback.assert_called_once_with()
        self.spotify.pause_playback.assert_called_once_with()
        self.spotify.start_playback.assert_not_called()
        self.assertEqual(self.spotify.requests_timeout, 8)


class TestSpotifyStartup(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.env_file = Path(folder.name) / ".env"
        env_patch = patch("settings.ENV_FILE", self.env_file)
        env_patch.start()
        self.addCleanup(env_patch.stop)

    @patch("dashboard.spotify_auth")
    def test_unset_or_explicitly_disabled_skips_auth(self, auth):
        with patch.dict("settings.os.environ", {}, clear=True):
            self.assertIsNone(spotify_for_startup(None, {}))
        self.env_file.write_text("SPOTIPY_CLIENT_ID=example\n", encoding="utf-8")
        self.assertIsNone(spotify_for_startup(False, {}, interactive=True))
        self.assertIsNone(spotify_for_startup(None, {"screens": ["clock", "host"]}))
        auth.assert_not_called()

    @patch("dashboard.spotify_auth")
    def test_configured_startup_reads_custom_dotenv_key_without_prompting(self, auth):
        self.env_file.write_text('DESK_SPOTIFY_ID="example"\n', encoding="utf-8-sig")
        settings = {"spotify": {"client_id_env": "DESK_SPOTIFY_ID"}}
        with patch.dict("settings.os.environ", {}, clear=True):
            self.assertIs(spotify_for_startup(None, settings, interactive=True), auth.return_value)
        auth.assert_called_once_with("example", interactive=False)

    @patch("dashboard.spotify_auth", side_effect=RuntimeError("Missing cache"))
    def test_missing_cache_leaves_other_screens_available(self, auth):
        settings = {"screens": ["spotify", "clock"]}
        with patch.dict("settings.os.environ", {"SPOTIPY_CLIENT_ID": "example"}), patch("builtins.print"):
            dashboard = Dashboard(spotify_for_startup(None, settings), settings)
        self.assertEqual(dashboard.pages, ["clock"])


if __name__=="__main__":unittest.main()
