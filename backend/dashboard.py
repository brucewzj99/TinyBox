"""Shared dashboard and Spotify integration. No Bluetooth dependencies."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
import datetime as dt
import os
import secrets
import textwrap
from threading import Event, Lock, Thread
import time
import unicodedata
from codex_usage import CodexUsage, DEFAULT_REFRESH_SECONDS
from extra_screens import Weather, claude_status, local_agents, read_recent_status
from layouts import configured_layouts, selected_pages, enabled_widgets, compact_frame
from settings import ROOT, DEFAULT_SCREENS, OPTIONAL_SCREENS, config, rotation_seconds, screen_refresh_seconds, spotify_client_id

CACHE = ROOT / ".spotify-token-cache"
SCOPES = "user-read-playback-state user-read-currently-playing user-modify-playback-state"
REDIRECT = "http://127.0.0.1:8888/callback"
BUTTONS = {"BTN_UL": "upper_left", "BTN_UR": "upper_right", "BTN_LL": "lower_left", "BTN_LR": "lower_right"}
COMMANDS = {"NEXT","PREV","TOGGLE","REFRESH","PAGE_NEXT","PAGE_PREV"} | BUTTONS.keys()
BUTTON_ACTIONS = {"previous", "next", "lock", "shortcut", "refresh", "previous_track", "next_track", "play_pause", "legacy"}
SPOTIFY_COMMAND_TIMEOUT = 8
SPOTIFY_REFRESH_SECONDS = 3


class SpotifyCommandTimeout(RuntimeError):
    pass

def clean(value):
    return " ".join(unicodedata.normalize("NFKD", str(value or "")).encode("ascii","ignore").decode().split())

def clip(value, width=13):
    s=clean(value)
    return s if len(s)<=width else s[:width-3]+"..."

def frame(header, title, subtitle="", detail="", playing=False, progress=0):
    return ["H:"+clip(header,9),"T:"+clip(title),"U:"+clip(subtitle),"A:"+clip(detail),
            f"P:{int(bool(playing))}{max(0,min(100,int(progress))):03d}"]

def spotify_frame(state, elapsed=0):
    state=state or {}; item=state.get("item") or {}
    lines=textwrap.wrap(clean(item.get("name")) or "No track",width=13)
    second=lines[1] if len(lines)>1 else ""
    if len(lines)>2: second=second[:10]+"..."
    artist=", ".join(a.get("name","") for a in item.get("artists",[])) or (item.get("show") or {}).get("name","")
    duration=item.get("duration_ms") or 0
    position = state.get("progress_ms") or 0
    if state.get("is_playing"):
        position += 1000 * elapsed
    progress = round(100 * position / duration) if duration else 0
    return frame("SPOTIFY",lines[0],second,artist,state.get("is_playing"),progress)

def spotify_auth(client_id, interactive=False):
    import spotipy
    from spotipy.oauth2 import SpotifyPKCE
    from spotipy.cache_handler import CacheFileHandler
    if not client_id and interactive:
        client_id = input("Spotify Client ID: ").strip()
    if not client_id:
        raise RuntimeError("Set the Spotify Client ID in .env.")
    if os.name!="nt": os.umask(0o077)
    cache=CacheFileHandler(cache_path=str(CACHE))
    oauth=SpotifyPKCE(client_id=client_id, redirect_uri=REDIRECT, scope=SCOPES, state=secrets.token_urlsafe(24),cache_handler=cache,open_browser=interactive,requests_timeout=4)
    if not interactive and not oauth.validate_token(cache.get_cached_token()):
        raise RuntimeError("No valid Spotify cache. Authorize on PC and transfer cache privately.")
    if interactive: oauth.get_access_token()
    return spotipy.Spotify(auth_manager=oauth,requests_timeout=8,retries=0,status_retries=0)


def spotify_for_startup(enabled, settings, interactive=False):
    if enabled is False or "spotify" not in enabled_widgets(settings):
        return None
    client_id = spotify_client_id(settings)
    if not client_id and enabled is None:
        return None
    try:
        return spotify_auth(client_id, interactive=interactive and enabled is True)
    except Exception as error:
        print(f"Spotify unavailable ({type(error).__name__}). Authorize on desktop with --auth-only and check the local cache.", flush=True)
        return None


class Dashboard:
    def __init__(self, spotify=None, settings=None):
        self.spotify=spotify
        settings=config() if settings is None else settings
        self.layouts = configured_layouts(settings)
        self.pages = [p for p in selected_pages(settings) if p != "spotify" or spotify]
        if not self.pages: self.pages=["clock"]
        self.settings = settings
        self.rotate=settings.get("auto_rotate",True)
        self.locked = False
        self.shortcut_return = None
        self.shortcut_until = 0.0
        self.spotify_refresh = max(3, int(settings.get("spotify", {}).get("refresh_seconds", SPOTIFY_REFRESH_SECONDS)))
        self.index=0;self.changed=time.monotonic();self.state=None;self.fetched=0;self.retry=0;self.error=False
        self.lock = Lock()
        self.spotify_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tinybox-spotify") if spotify else None
        self.refresh_future = self.command_future = None
        self.widgets = enabled_widgets(settings)
        self.codex = None
        if "codex" in self.widgets:
            refresh_seconds = settings.get("codex", {}).get("refresh_seconds", DEFAULT_REFRESH_SECONDS)
            self.codex = CodexUsage(refresh_seconds)
        self.weather = Weather(settings.get("weather", {})) if self.widgets & {"weather", "rain"} else None
        self.background_stop = Event()
        self.background_thread = None

    def start_background(self):
        """Runtime-only prefetch; never block startup, rendering or button input."""
        if self.background_thread is not None:
            return
        def update():
            while not self.background_stop.is_set():
                with self.lock:
                    if self.weather:
                        self.weather.lines()
                    if self.codex:
                        self.codex.lines()
                self.background_stop.wait(1)
        self.background_thread = Thread(target=update, name="tinybox-prefetch", daemon=True)
        self.background_thread.start()

    def close(self):
        self.background_stop.set()
        if self.background_thread:
            self.background_thread.join()
        for provider in (self.weather, self.codex):
            if provider:
                provider.worker.shutdown(wait=False, cancel_futures=True)
        if self.spotify_worker:
            self.spotify_worker.shutdown(wait=False, cancel_futures=True)

    def current_widgets(self):
        return self.layouts[self.page][1] if self.page in self.layouts else (self.page,)
    @property
    def page(self): return self.pages[self.index]
    @property
    def interval(self): return rotation_seconds(self.settings, self.page)
    def move(self,direction):
        self.shortcut_return = None
        self.index=(self.index+direction)%len(self.pages);self.changed=time.monotonic()

    def update_rotation(self, now):
        if self.shortcut_return is not None:
            if now >= self.shortcut_until:
                self.index, self.locked = self.shortcut_return
                self.shortcut_return = None
                self.changed = now
            return
        if self.rotate and not self.locked and now - self.changed >= self.interval:
            self.move(1)

    def button_action(self, cmd):
        settings = self.settings.get("buttons")
        if not isinstance(settings, dict):
            settings = {}
        action = settings.get(BUTTONS[cmd], "legacy")
        if not isinstance(action, str) or action not in BUTTON_ACTIONS:
            action = "legacy"
        if action == "legacy":
            music = "spotify" in self.current_widgets()
            return {"BTN_UL": "PREV" if music else "PAGE_PREV",
                    "BTN_UR": "NEXT" if music else "PAGE_NEXT",
                    "BTN_LL": "TOGGLE" if music else "REFRESH",
                    "BTN_LR": "PAGE_NEXT"}[cmd]
        if action == "lock":
            if self.shortcut_return is not None:
                self.shortcut_return = None
                self.locked = True
            else:
                self.locked = not self.locked
            self.changed = time.monotonic()
            return None
        if action == "shortcut":
            target = settings.get("shortcut_screen", "clock")
            if target not in self.pages:
                return None
            try:
                duration = float(settings.get("shortcut_seconds", 10))
                if not 2 <= duration <= 300:
                    duration = 10
            except (TypeError, ValueError, OverflowError):
                duration = 10
            if self.shortcut_return is None:
                self.shortcut_return = (self.index, self.locked)
            self.index = self.pages.index(target)
            self.changed = time.monotonic()
            self.shortcut_until = self.changed + duration
            return None
        return {"previous": "PAGE_PREV", "next": "PAGE_NEXT", "refresh": "REFRESH",
                "previous_track": "PREV", "next_track": "NEXT", "play_pause": "TOGGLE"}[action]
    def spotify_error(self, error, minimum_delay):
        try:
            delay = max(minimum_delay, int((getattr(error, "headers", None) or {}).get("Retry-After", minimum_delay)))
        except (ValueError, TypeError):
            delay = minimum_delay
        with self.lock:
            self.error = True
            self.retry = time.monotonic() + delay

    def fetch(self):
        try:
            state = self.spotify.current_playback() or {}
        except Exception as e:
            self.spotify_error(e, 10)
            print("Spotify fetch failed:",type(e).__name__,flush=True)
            return
        with self.lock:
            self.state = state
            self.fetched = time.monotonic()
            self.error = False

    def packets(self):
        with self.lock:
            now = time.monotonic()
            self.update_rotation(now)
            page = self.page
            global_battery = self.settings.get("show_battery", True) is not False
            if page not in self.layouts:
                packets = self.widget_frame(page, now)
                if not global_battery and page != "gif":
                    packets[0] = "H:W2F0" + packets[0][2:]
                return packets
            layout, widgets, battery = self.layouts[page]
            battery = global_battery and battery
            if layout == "full":
                packets = self.widget_frame(widgets[0], now)
                # Full custom layouts retain native full-screen renderers.
                # Prefix standard headers only when suppressing the battery.
                if not battery and widgets[0] != "gif":
                    packets[0] = "H:W2F0" + packets[0][2:]
                return packets
            first = self.compact_widget(widgets[0], now)
            second = self.compact_widget(widgets[1], now)
            return compact_frame(layout, widgets, first, second, battery, clip)

    def widget_frame(self, page, now):
        if page == "gif":
            return frame("GIF", "Animation", "On TinyScreen")
        if page == "codex":
            return frame("CODEX", *self.codex.lines())
        if page in ("weather", "rain"):
            lines = self.weather.lines()
            if page == "rain":
                return frame("RAIN", lines[2] or lines[0], "Daily max", progress=self.weather.condition)
            return frame("WEATHER", *lines, progress=self.weather.condition)
        if page == "agents":
            return frame("AGENTS", *local_agents())
        if page == "claude":
            return frame("CLAUDE", *claude_status())
        if page == "spotify":
            if not self.spotify:
                return frame("SPOTIFY", "Not connected")
            if (now >= self.retry and (self.state is None or now - self.fetched >= self.spotify_refresh)
                    and (self.refresh_future is None or self.refresh_future.done())
                    and (self.command_future is None or self.command_future.done())):
                self.refresh_future = self.spotify_worker.submit(self.fetch)
            if self.error:
                return frame("SPOTIFY", "API unavailable", "Check host")
            if self.state is None:
                return frame("SPOTIFY", "Loading...")
            return spotify_frame(self.state, now - self.fetched if self.fetched else 0)
        if page == "clock":
            local = dt.datetime.now().astimezone()
            return frame("CLOCK", local.strftime("%H:%M:%S"), local.strftime("%a %d %b"), "Local time")
        if page in ("host", "cpu", "ram"):
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                if page == "cpu":
                    return frame("CPU", f"{cpu:.0f}%", "CPU usage", progress=cpu)
                if page == "ram":
                    return frame("RAM", f"{ram:.0f}%", "RAM usage", progress=ram)
                return frame("HOST", f"CPU {cpu:.0f}%", f"RAM {ram:.0f}%")
            except (ImportError, OSError, RuntimeError):
                return frame(page.upper(), "Online", "Stats unavailable")
        data = read_recent_status(ROOT / "status.json")
        if data is not None:
            return frame(data.get("header", "STATUS"), data.get("title"), data.get("subtitle"), data.get("detail"))
        return frame("STATUS", "TinyBox online", "No status feed", "Host running")

    def compact_widget(self, widget, now):
        packets = self.widget_frame(widget, now)
        title, subtitle, detail = (p[2:] for p in packets[1:4])
        if widget == "weather":
            # A one-digit weather icon category and a compact high/low line.
            title = title.removeprefix("Now ")
            subtitle = str(self.weather.icon) + subtitle.replace("Hi ", "H").replace(" Lo ", "L")
            if detail.endswith("*") and len(subtitle) < 8:
                subtitle += "*"
        elif widget == "spotify":
            subtitle = detail
        elif widget == "clock":
            title = title[:5]
        elif widget == "rain":
            subtitle = "Daily max"
        return title, subtitle, packets[4][2:]

    def next_refresh_delay(self, settings=None):
        settings = self.settings if settings is None else settings
        with self.lock:
            delay = screen_refresh_seconds(settings, self.page)
            if self.page in self.layouts and self.page not in (settings.get("screen_refresh_seconds") or {}):
                delay = min(screen_refresh_seconds(settings, w) for w in self.current_widgets())
            if self.shortcut_return is not None:
                delay = min(delay, max(0, self.shortcut_until - time.monotonic()))
            elif self.rotate and not self.locked:
                delay = min(delay, max(0, self.interval - (time.monotonic() - self.changed)))
            return delay

    def command(self,cmd):
        if cmd not in COMMANDS:raise ValueError("Unsupported command")
        with self.lock:
            if cmd in BUTTONS:
                cmd = self.button_action(cmd)
                if cmd is None:
                    return
            if cmd in ("PAGE_NEXT", "PAGE_PREV"):
                self.move(1 if cmd == "PAGE_NEXT" else -1)
                return
            if cmd == "REFRESH":
                if "codex" in self.current_widgets() and self.codex:
                    self.codex.request_refresh()
                if self.weather and set(self.current_widgets()) & {"weather", "rain"}:
                    self.weather.request_refresh()
                self.fetched = 0
                return
            if "spotify" not in self.current_widgets() or not self.spotify:
                return
            if time.monotonic() < self.retry:
                raise RuntimeError("Spotify cooldown")
            if self.command_future is not None and not self.command_future.done():
                raise RuntimeError("Spotify command in progress")
            deadline = time.monotonic() + SPOTIFY_COMMAND_TIMEOUT
            future = self.spotify_worker.submit(self.playback_command, cmd, deadline)
            self.command_future = future
        try:
            future.result(timeout=max(0, deadline - time.monotonic()))
        except FutureTimeout:
            message = "Spotify command expired before execution" if future.cancel() else "Spotify command timed out; result unknown"
            raise SpotifyCommandTimeout(message) from None

    def spotify_call(self, method, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SpotifyCommandTimeout("Spotify command expired")
        original_timeout = self.spotify.requests_timeout
        self.spotify.requests_timeout = min(original_timeout, remaining)
        try:
            return method()
        finally:
            self.spotify.requests_timeout = original_timeout

    def playback_command(self, cmd, deadline):
        with self.lock:
            if time.monotonic() < self.retry:
                raise RuntimeError("Spotify cooldown")
        try:
            if cmd == "NEXT":
                method = self.spotify.next_track
            elif cmd == "PREV":
                method = self.spotify.previous_track
            else:
                state = self.spotify_call(self.spotify.current_playback, deadline) or {}
                method = self.spotify.pause_playback if state.get("is_playing") else self.spotify.start_playback
            self.spotify_call(method, deadline)
        except SpotifyCommandTimeout:
            raise
        except Exception as e:
            self.spotify_error(e, 5)
            raise
        finally:
            # A timed-out provider write may still have succeeded. Fetch state
            # again when possible, without repeating the command.
            with self.lock:
                self.fetched = 0
