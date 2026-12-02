"""Read rate limits from the local Codex CLI without blocking display updates."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import time
from settings import env_value

REFRESH_SECONDS = 300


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


async def read_limits():
    binary = env_value("TINYBOX_CODEX_BIN") or "codex"
    process = await asyncio.create_subprocess_exec(
        binary, "app-server", "--listen", "stdio://",
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        return await asyncio.wait_for(exchange(process), timeout=8)
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        await process.communicate()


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


def fetch_lines():
    try:
        return usage_lines(asyncio.run(read_limits()), time.time())
    except FileNotFoundError:
        return ("CLI missing", "Install Codex", "")
    except (OSError, RuntimeError, ValueError, AttributeError, asyncio.TimeoutError):
        return ("Usage unknown", "Check login", "")


class CodexUsage:
    def __init__(self):
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tinybox-codex")
        self.future = None
        self.next_check = 0
        self.latest = ("Loading...", "", "")

    def lines(self):
        if self.future is not None and self.future.done():
            self.latest = self.future.result()
            self.future = None
        now = time.monotonic()
        if self.future is None and now >= self.next_check:
            self.future = self.worker.submit(fetch_lines)
            self.next_check = now + REFRESH_SECONDS
        return self.latest
