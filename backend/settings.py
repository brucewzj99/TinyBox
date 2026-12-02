"""Local TinyBox settings shared by the desktop bridge and Android backend."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
ENV_FILE = ROOT.parent / ".env"
DEFAULT_SCREENS = ("clock", "host", "spotify", "codex", "status")
DEFAULT_SPOTIFY_ENV = "SPOTIPY_CLIENT_ID"


def prepare_desktop_files():
    """Create starter files once and preserve users' existing settings."""
    for target, template in (
        (CONFIG, ROOT / "config.example.json"),
        (ENV_FILE, ROOT.parent / ".env.example"),
    ):
        if target.exists():
            continue
        content = template.read_text(encoding="utf-8")
        try:
            with target.open("x", encoding="utf-8") as file:
                file.write(content)
        except FileExistsError:
            pass


def config():
    if not CONFIG.exists():
        return {}
    return json.loads(CONFIG.read_text(encoding="utf-8-sig"))


def display_refresh_seconds(settings):
    seconds = float(settings.get("display_refresh_seconds", 1))
    return max(1, seconds) if math.isfinite(seconds) else 1


def env_value(name):
    if name in os.environ:
        return os.environ[name].strip()
    if ENV_FILE.is_file():
        from dotenv import dotenv_values
        values = dotenv_values(ENV_FILE, interpolate=False, encoding="utf-8-sig")
        return (values.get(name) or "").strip()
    return ""


def spotify_client_id(settings):
    name = settings.get("spotify", {}).get("client_id_env", DEFAULT_SPOTIFY_ENV)
    return env_value(name) if name else ""
