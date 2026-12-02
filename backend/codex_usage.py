"""Read rate limits from the local Codex CLI without blocking display updates."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
import json
import os
import shutil
import sys
import time
from settings import env_value

DEFAULT_REFRESH_SECONDS = 60


def codex_executable():
    configured = env_value("TINYBOX_CODEX_BIN")
    command = os.path.expandvars(os.path.expanduser(configured)) if configured else "codex"
    binary = shutil.which(command)
    if binary is None and not configured and sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            install_dir = os.path.join(local_app_data, "Programs", "OpenAI", "Codex", "bin")
            binary = shutil.which("codex", path=install_dir)
    if binary is None:
        raise FileNotFoundError("Install Codex CLI or set TINYBOX_CODEX_BIN in .env to its executable path.")
    return binary


async def exchange(process):
    async def send(message):
        process.stdin.write(json.dumps(message).encode("utf-8") + b"\n")
        await process.stdin.drain()

    async def reply(request_id):
        while True:
            line = await process.stdout.readline()
            if not line:
                raise RuntimeError("Codex app server closed the connection")
            message = json.loads(line)
            if message.get("id") == request_id:
                result = message.get("result")
                if not isinstance(result, dict):
                    raise RuntimeError("Codex app server request failed")
                return result

    await send({
        "id": 1,
        "method": "initialize",
        "params": {"clientInfo": {"name": "tinybox", "title": "TinyBox", "version": "0.1.0"}},
    })
    await reply(1)
    await send({"method": "initialized"})
    await send({"id": 2, "method": "account/rateLimits/read"})
    return await reply(2)


async def read_limits(binary=None):
    process = await asyncio.create_subprocess_exec(
        binary or codex_executable(), "app-server", "--listen", "stdio://",
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        return await asyncio.wait_for(exchange(process), timeout=8)
    finally:
        process.stdin.close()
        if process.returncode is None:
            with suppress(ProcessLookupError):
                process.kill()
        with suppress(asyncio.TimeoutError):
            await asyncio.wait_for(process.communicate(), timeout=1)


def window_label(minutes, fallback):
    if type(minutes) is not int or minutes <= 0:
        return fallback
    if minutes % 1440 == 0:
        return f"{minutes // 1440}d"
    if minutes % 60 == 0:
        return f"{minutes // 60}h"
    return f"{minutes}m"


def usage_lines(result, now):
    by_limit = result.get("rateLimitsByLimitId") or {}
    limits = by_limit.get("codex") or result.get("rateLimits") or {}
    lines = []
    resets = []
    for key, fallback in (("primary", "A"), ("secondary", "B")):
        window = limits.get(key) or {}
        used = window.get("usedPercent")
        if type(used) is not int or used < 0:
            continue
        label = window_label(window.get("windowDurationMins"), fallback)
        lines.append(f"{label} {max(0, 100 - used)}% left")
        reset = window.get("resetsAt")
        if type(reset) is int and reset > now:
            resets.append(reset)
    if not lines:
        return ("No quota data", "Check account", "")
    detail = ""
    if resets:
        minutes = max(1, int((min(resets) - now) / 60))
        if minutes >= 1440:
            detail = f"Rst {minutes // 1440}d {minutes % 1440 // 60}h"
        elif minutes >= 60:
            detail = f"Rst {minutes // 60}h {minutes % 60}m"
        else:
            detail = f"Rst {minutes}m"
    return (lines[0], lines[1] if len(lines) > 1 else "", detail)


def fetch_lines(binary=None):
    try:
        return usage_lines(asyncio.run(read_limits(binary)), time.time())
    except FileNotFoundError:
        return ("CLI missing", "Install Codex", "See PC guide")
    except asyncio.TimeoutError:
        return ("CLI timed out", "See PC guide", "")
    except (OSError, RuntimeError, ValueError, AttributeError):
        return ("Usage unknown", "Check login", "")


class CodexUsage:
    def __init__(self, refresh_seconds=DEFAULT_REFRESH_SECONDS):
        self.refresh_seconds = max(30, int(refresh_seconds))
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tinybox-codex")
        self.future = None
        self.next_check = 0
        self.latest = ("Loading...", "", "")

    def request_refresh(self):
        if self.future is None or self.future.done():
            self.next_check = 0

    def lines(self):
        if self.future is not None and self.future.done():
            self.latest = self.future.result()
            self.future = None
        now = time.monotonic()
        if self.future is None and now >= self.next_check:
            self.future = self.worker.submit(fetch_lines)
            self.next_check = now + self.refresh_seconds
        return self.latest


if __name__ == "__main__":
    try:
        binary = codex_executable()
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    print(f"Codex CLI: {binary}")
    print(*filter(None, fetch_lines(binary)), sep="\n")
