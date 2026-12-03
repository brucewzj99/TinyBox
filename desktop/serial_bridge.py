"""USB serial transport for a TinyZero running the TinyBox USB firmware."""
import asyncio
from contextlib import suppress
import time

from dashboard import COMMANDS, SPOTIFY_COMMAND_TIMEOUT

BAUD = 115200
USB_IDS = (0x03EB, 0x8009)  # TinyZero application mode, not its bootloader.


def find_port(ports):
    matches = [port.device for port in ports if (port.vid, port.pid) == USB_IDS]
    if len(matches) > 1:
        raise RuntimeError("Multiple TinyCircuits devices found; select one with --port")
    return matches[0] if matches else None


def identify(port):
    """Prove this is TinyBox before sending display data to a serial device."""
    deadline = time.monotonic() + 3
    next_hello = 0
    pending = bytearray()
    while time.monotonic() < deadline:
        now = time.monotonic()
        if now >= next_hello:
            if port.write(b"HELLO:TINYBOX\n") != len(b"HELLO:TINYBOX\n"):
                raise OSError("Incomplete serial write")
            next_hello = now + 0.5
        pending.extend(port.readline(64))
        while b"\n" in pending:
            line, _, tail = pending.partition(b"\n")
            pending = bytearray(tail)
            if line.strip() == b"TINYBOX:USB:1":
                return
        if len(pending) > 64:
            pending.clear()
    raise RuntimeError("No TinyBox USB firmware response; check the port and firmware")


async def read_commands(port, queue):
    pending = bytearray()
    overflow = False
    while True:
        data = await asyncio.to_thread(port.readline, 64)
        for byte in data:
            if byte == 10:
                if not overflow:
                    cmd = pending.strip(b"\0\r").decode("ascii", "ignore")
                    if cmd in COMMANDS and not queue.full():
                        queue.put_nowait((cmd, time.monotonic() + SPOTIFY_COMMAND_TIMEOUT))
                pending.clear()
                overflow = False
            elif not overflow:
                if len(pending) < 64:
                    pending.append(byte)
                else:
                    pending.clear()
                    overflow = True


async def send_frames(port, dashboard, settings, refresh, debug):
    while True:
        refresh.clear()
        started = time.monotonic()
        packets = await asyncio.to_thread(dashboard.packets)
        delay = dashboard.next_refresh_delay(settings)
        for packet in packets:
            data = (packet + "\n").encode("ascii")
            if await asyncio.to_thread(port.write, data) != len(data):
                raise OSError("Incomplete serial write")
            # Give the small USB receive buffer time to be serviced.
            await asyncio.sleep(0.01)
        if debug:
            print(" | ".join(packets), flush=True)
        remaining = delay - (time.monotonic() - started)
        if remaining > 0:
            with suppress(asyncio.TimeoutError):
                await asyncio.wait_for(refresh.wait(), remaining)


async def serial_session(port, dashboard, settings, debug, handle_buttons):
    await asyncio.to_thread(identify, port)
    print("Connected to TinyBox over USB", flush=True)
    queue = asyncio.Queue(maxsize=10)
    refresh = asyncio.Event()
    tasks = [asyncio.create_task(read_commands(port, queue)),
             asyncio.create_task(send_frames(port, dashboard, settings, refresh, debug)),
             asyncio.create_task(handle_buttons(dashboard, queue, refresh))]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
        raise OSError("USB session stopped")
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def run_serial(dashboard, port_name, settings, debug, handle_buttons):
    import serial
    from serial.tools import list_ports

    while True:
        try:
            name = port_name or find_port(list_ports.comports())
            if not name:
                print("Waiting for TinyZero USB...", flush=True)
                await asyncio.sleep(3)
                continue
            with serial.Serial(name, BAUD, timeout=0.2, write_timeout=1) as port:
                await serial_session(port, dashboard, settings, debug, handle_buttons)
        except (OSError, RuntimeError, serial.SerialException) as error:
            print("USB error:", str(error) if isinstance(error, RuntimeError) else type(error).__name__, flush=True)
            await asyncio.sleep(3)
