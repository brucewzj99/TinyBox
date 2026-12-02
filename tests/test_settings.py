import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))
from settings import config, display_refresh_seconds, env_value, prepare_desktop_files, screen_refresh_seconds, spotify_client_id


class TestLocalSettings(unittest.TestCase):
    def test_desktop_frame_interval_defaults_to_one_second(self):
        self.assertEqual(display_refresh_seconds({}), 1)
        self.assertEqual(display_refresh_seconds({"display_refresh_seconds": 0.2}), 1)
        self.assertEqual(display_refresh_seconds({"display_refresh_seconds": 2.5}), 2.5)

    def test_screen_intervals_and_legacy_configuration(self):
        self.assertEqual(screen_refresh_seconds({}, "clock"), 1)
        self.assertEqual(screen_refresh_seconds({}, "codex"), 10)
        self.assertEqual(screen_refresh_seconds({"screen_refresh_seconds": {"status": 8}}, "status"), 8)
        self.assertEqual(screen_refresh_seconds({"screen_refresh_seconds": {"status": 90}}, "status"), 25)
        self.assertEqual(screen_refresh_seconds({"display_refresh_seconds": 2}, "codex"), 2)

    def test_first_run_creates_files_and_second_run_preserves_them(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            backend = root / "backend"
            backend.mkdir()
            config_file = backend / "config.json"
            env_file = root / ".env"
            copyfile(REPO / ".env.example", root / ".env.example")
            copyfile(REPO / "backend/config.example.json", backend / "config.example.json")
            with patch("settings.ROOT", backend), patch("settings.CONFIG", config_file), patch("settings.ENV_FILE", env_file):
                prepare_desktop_files()
                self.assertEqual(config()["screens"], ["clock", "host", "spotify", "codex", "claude", "agents", "weather", "status"])
                self.assertIn("SPOTIFY_CLIENT_ID=\n", env_file.read_text())
                custom = {"screens": ["host", "clock"], "auto_rotate": False}
                config_file.write_text(json.dumps(custom), encoding="utf-8-sig")
                env_file.write_text("SPOTIFY_CLIENT_ID=my-local-id\n", encoding="utf-8")
                prepare_desktop_files()
                self.assertEqual(config(), custom)
                self.assertEqual(env_file.read_text(), "SPOTIFY_CLIENT_ID=my-local-id\n")

    def test_process_environment_overrides_dotenv_including_blank(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("SPOTIFY_CLIENT_ID=file-value\n", encoding="utf-8")
            with patch("settings.ENV_FILE", path), patch.dict("settings.os.environ", {}, clear=True):
                self.assertEqual(env_value("SPOTIFY_CLIENT_ID"), "file-value")
                with patch.dict("settings.os.environ", {"SPOTIFY_CLIENT_ID": " shell-value "}):
                    self.assertEqual(env_value("SPOTIFY_CLIENT_ID"), "shell-value")
                with patch.dict("settings.os.environ", {"SPOTIFY_CLIENT_ID": ""}):
                    self.assertEqual(env_value("SPOTIFY_CLIENT_ID"), "")

    def test_spotify_canonical_and_legacy_aliases(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("SPOTIPY_CLIENT_ID=legacy-file\n", encoding="utf-8")
            with patch("settings.ENV_FILE", path), patch.dict("settings.os.environ", {}, clear=True):
                self.assertEqual(spotify_client_id({}), "legacy-file")
                path.write_text("SPOTIFY_CLIENT_ID=new-file\nSPOTIPY_CLIENT_ID=legacy-file\n", encoding="utf-8")
                self.assertEqual(spotify_client_id({}), "new-file")
                with patch.dict("settings.os.environ", {"SPOTIPY_CLIENT_ID": "legacy-process"}):
                    self.assertEqual(spotify_client_id({}), "legacy-process")
                    with patch.dict("settings.os.environ", {"SPOTIFY_CLIENT_ID": "new-process"}):
                        self.assertEqual(spotify_client_id({}), "new-process")
                        self.assertEqual(spotify_client_id({"spotify": {"client_id_env": "SPOTIPY_CLIENT_ID"}}), "new-process")
                    with patch.dict("settings.os.environ", {"SPOTIFY_CLIENT_ID": ""}):
                        self.assertEqual(spotify_client_id({}), "")
                self.assertEqual(spotify_client_id({"spotify": {"client_id_env": "CUSTOM_ID"}}), "")
