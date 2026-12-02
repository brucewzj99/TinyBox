"""Local TinyBox settings shared by the desktop bridge and Android backend."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
ENV_FILE = ROOT.parent / ".env"
DEFAULT_SCREENS = ("clock", "host", "spotify", "codex", "claude", "agents", "weather", "status")
OPTIONAL_SCREENS = ("gif", "cpu", "ram", "rain")
DEFAULT_SPOTIFY_ENV = "SPOTIFY_CLIENT_ID"
DEFAULT_SCREEN_REFRESH = {"clock": 1, "host": 3, "spotify": 3, "codex": 10, "claude": 5, "agents": 5, "weather": 10, "status": 5, "gif": 3, "cpu": 3, "ram": 3, "rain": 10}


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


def rotation_seconds(settings, page=None):
    """Global dwell time, optionally overridden for an individual screen."""
    def duration(value, fallback):
        try:
            seconds = float(value)
            if not math.isfinite(seconds):
                return fallback
            return max(2, seconds)
        except (ValueError, TypeError, OverflowError):
            return fallback

    default = duration(settings.get("rotation_seconds", 15), 15)
    overrides = settings.get("screen_rotation_seconds", {})
    if page is not None and isinstance(overrides, dict):
        return duration(overrides.get(page, default), default)
    return default


def display_refresh_seconds(settings):
    seconds = float(settings.get("display_refresh_seconds", 1))
    return max(1, seconds) if math.isfinite(seconds) else 1


def screen_refresh_seconds(settings, page):
    values = settings.get("screen_refresh_seconds")
    if values is None and "display_refresh_seconds" in settings:
        return min(25, display_refresh_seconds(settings))
    values = values or {}
    seconds = float(values.get(page, DEFAULT_SCREEN_REFRESH.get(page, 1)))
    return min(25, max(1, seconds)) if math.isfinite(seconds) else 1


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
