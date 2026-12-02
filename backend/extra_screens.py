"""Local agent process counts and an optional Open-Meteo forecast."""
from concurrent.futures import ThreadPoolExecutor
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from settings import ROOT


def local_agents():
    try:
        import psutil
    except ImportError:
        return "Stats missing", "Install psutil", ""
    counts = {"codex": 0, "claude": 0}
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info["name"] or "").lower().removesuffix(".exe")
            if name in counts:
                counts[name] += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return f"Codex: {counts['codex']}", f"Claude: {counts['claude']}", "Local processes"


def read_recent_status(path, max_age=120):
    """Return a fresh status object, or None for missing or invalid data."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            return None
        age = time.time() - float(data["updated_at"])
        if 0 <= age <= max_age:
            return data
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        pass
    return None


def claude_status():
    agents = local_agents()
    if agents[0] == "Stats missing":
        return agents
    data = read_recent_status(ROOT / "claude-status.json")
    if data is not None:
        return agents[1], data.get("title", "Usage unknown"), data.get("detail", "")
    return agents[1], "Usage unknown", "Local processes"


def weather_forecast(latitude, longitude, include_code=False):
    query = urlencode({
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "auto", "forecast_days": 1,
    })
    request = Request("https://api.open-meteo.com/v1/forecast?" + query, headers={"User-Agent": "TinyBox/1.0"})
    with urlopen(request, timeout=8) as response:
        data = json.load(response)
    current = data["current"]["temperature_2m"]
    daily = data["daily"]
    high = daily["temperature_2m_max"][0]
    low = daily["temperature_2m_min"][0]
    rain = daily["precipitation_probability_max"][0]
    result = (f"Now {current:.0f} C", f"Hi {high:.0f} Lo {low:.0f}", f"Rain {rain:.0f}%")
    if not include_code:
        return result
    code = data["current"].get("weather_code")
    return (*result, code if isinstance(code, int) and 0 <= code <= 99 else 100)


def weather_icon(code):
    if code == 0:
        return 1  # sun
    if code in (1, 2):
        return 2  # partly cloudy
    if code in (3, 45, 48):
        return 3  # cloud/fog
    if 51 <= code <= 82 and code not in (71, 73, 75, 77):
        return 4  # rain
    if code in (71, 73, 75, 77, 85, 86):
        return 5  # snow
    if 95 <= code <= 99:
        return 6  # storm
    return 0


class Weather:
    def __init__(self, settings):
        self.latitude = float(settings.get("latitude", 1.3521))
        self.longitude = float(settings.get("longitude", 103.8198))
        self.refresh = max(300, int(settings.get("refresh_seconds", 900)))
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tinybox-weather")
        self.future = None
        self.next_check = 0
        self.latest = ("Loading...", "", "")
        self.condition = 100
        self.has_data = False

    @property
    def icon(self):
        return weather_icon(self.condition)

    def request_refresh(self):
        if self.future is None or self.future.done():
            self.next_check = 0

    def lines(self):
        if self.future is not None and self.future.done():
            try:
                *lines, self.condition = self.future.result()
                self.latest = tuple(lines)
                self.has_data = True
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                if not self.has_data:
                    self.latest = ("Weather error", "Check network", "")
                else:
                    self.latest = (*self.latest[:2], self.latest[2].replace("*", "") + "*")
                self.next_check = min(self.next_check, time.monotonic() + 60)
            self.future = None
        now = time.monotonic()
        if self.future is None and now >= self.next_check:
            self.future = self.worker.submit(weather_forecast, self.latitude, self.longitude, True)
            self.next_check = now + self.refresh
        return self.latest
