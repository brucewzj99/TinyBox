"""Shared dashboard and Spotify integration. No Bluetooth dependencies."""
import datetime as dt
import json
import os
from pathlib import Path
import secrets
import textwrap
import time
import unicodedata

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
CACHE = ROOT / ".spotify-token-cache"
SCOPES = "user-read-playback-state user-read-currently-playing user-modify-playback-state"
REDIRECT = "http://127.0.0.1:8888/callback"
COMMANDS = {"NEXT","PREV","TOGGLE","REFRESH","PAGE_NEXT","PAGE_PREV"}

def clean(value):
    return " ".join(unicodedata.normalize("NFKD", str(value or "")).encode("ascii","ignore").decode().split())

def clip(value, width=13):
    s=clean(value)
    return s if len(s)<=width else s[:width-3]+"..."

def frame(header, title, subtitle="", detail="", playing=False, progress=0):
    return ["H:"+clip(header,9),"T:"+clip(title),"U:"+clip(subtitle),"A:"+clip(detail),
            f"P:{int(bool(playing))}{max(0,min(100,int(progress))):03d}"]

def spotify_frame(state):
    state=state or {}; item=state.get("item") or {}
    lines=textwrap.wrap(clean(item.get("name")) or "No track",width=13)
    second=lines[1] if len(lines)>1 else ""
    if len(lines)>2: second=second[:10]+"..."
    artist=", ".join(a.get("name","") for a in item.get("artists",[])) or (item.get("show") or {}).get("name","")
    duration=item.get("duration_ms") or 0
    progress=round(100*(state.get("progress_ms") or 0)/duration) if duration else 0
    return frame("SPOTIFY",lines[0],second,artist,state.get("is_playing"),progress)

def config():
    return json.loads(CONFIG.read_text()) if CONFIG.exists() else {}

def spotify_auth(interactive=False):
    import spotipy
    from spotipy.oauth2 import SpotifyPKCE
    from spotipy.cache_handler import CacheFileHandler
    cid=os.environ.get("SPOTIPY_CLIENT_ID","").strip()
    if not cid and interactive: cid=input("Spotify Client ID: ").strip()
    if not cid: raise RuntimeError("Set SPOTIPY_CLIENT_ID.")
    if os.name!="nt": os.umask(0o077)
    cache=CacheFileHandler(cache_path=str(CACHE))
    oauth=SpotifyPKCE(client_id=cid, redirect_uri=REDIRECT, scope=SCOPES, state=secrets.token_urlsafe(24),cache_handler=cache,open_browser=interactive)
    if not interactive and not oauth.validate_token(cache.get_cached_token()):
        raise RuntimeError("No valid Spotify cache. Authorize on PC and transfer cache privately.")
    if interactive: oauth.get_access_token()
    return spotipy.Spotify(auth_manager=oauth,requests_timeout=8,retries=0,status_retries=0)

class Dashboard:
    def __init__(self, spotify=None, settings=None):
        self.spotify=spotify
        settings=config() if settings is None else settings
        allowed={"clock","spotify","host","status"}
        self.pages=[p for p in settings.get("screens",["clock","spotify","host","status"]) if p in allowed and (p!="spotify" or spotify)]
        if not self.pages: self.pages=["clock"]
        self.interval=max(5,int(settings.get("rotation_seconds",15)))
        self.rotate=settings.get("auto_rotate",True)
        self.index=0;self.changed=time.monotonic();self.state=None;self.fetched=0;self.retry=0;self.error=False
    @property
    def page(self): return self.pages[self.index]
    def move(self,direction):
        self.index=(self.index+direction)%len(self.pages);self.changed=time.monotonic()
    def fetch(self):
        now=time.monotonic()
        if not self.spotify or now<self.retry or (self.state is not None and now-self.fetched<5): return
        try:
            self.state=self.spotify.current_playback() or {};self.fetched=now;self.error=False
        except Exception as e:
            self.state=None;self.error=True
            try: delay=max(10,int((getattr(e,"headers",None) or {}).get("Retry-After",10)))
            except (ValueError,TypeError): delay=10
            self.retry=now+delay
            print("Spotify fetch failed:",type(e).__name__,flush=True)
    def packets(self):
        if self.rotate and time.monotonic()-self.changed>=self.interval:self.move(1)
        if self.page=="clock":
            now=dt.datetime.now().astimezone()
            return frame("CLOCK",now.strftime("%H:%M:%S"),now.strftime("%a %d %b"),"Local time")
        if self.page=="spotify":
            self.fetch()
            if self.error:return frame("SPOTIFY","API unavailable","Check host")
            return spotify_frame(self.state)
        if self.page=="host":
            try:
                import psutil
                return frame("HOST",f"CPU {psutil.cpu_percent()}%",f"RAM {psutil.virtual_memory().percent}%", "Host online")
            except (ImportError,OSError,RuntimeError):
                return frame("HOST","Online","Stats unavailable")
        # Optional external status producer. No invented usage values.
        try:
            data=json.loads((ROOT/"status.json").read_text())
            age=time.time()-float(data["updated_at"])
            if 0<=age<=120:return frame(data.get("header","STATUS"),data.get("title"),data.get("subtitle"),data.get("detail"))
        except (OSError,ValueError,KeyError,TypeError):pass
        return frame("STATUS","TinyBox online","No status feed","Host running")
    def command(self,cmd):
        if cmd not in COMMANDS:raise ValueError("Unsupported command")
        if cmd=="PAGE_NEXT":self.move(1);return
        if cmd=="PAGE_PREV":self.move(-1);return
        if cmd=="REFRESH":self.fetched=0;return
        if self.page!="spotify" or not self.spotify:return
        if time.monotonic()<self.retry:raise RuntimeError("Spotify cooldown")
        try:
            if cmd=="NEXT":self.spotify.next_track()
            elif cmd=="PREV":self.spotify.previous_track()
            elif cmd=="TOGGLE":
                if (self.spotify.current_playback() or {}).get("is_playing"):self.spotify.pause_playback()
                else:self.spotify.start_playback()
            self.fetched=0
        except Exception as e:
            self.error=True
            try: delay=max(5,int((getattr(e,"headers",None) or {}).get("Retry-After",5)))
            except (ValueError,TypeError):delay=5
            self.retry=time.monotonic()+delay
            raise
