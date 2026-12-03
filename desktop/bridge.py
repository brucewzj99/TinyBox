"""Desktop USB serial transport, with optional Bluetooth support."""
import argparse
import asyncio
from contextlib import suppress
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from dashboard import Dashboard, COMMANDS, SPOTIFY_COMMAND_TIMEOUT, SpotifyCommandTimeout, spotify_auth, spotify_for_startup
from settings import config, env_value, prepare_desktop_files, spotify_client_id
from bleak import BleakClient, BleakScanner
from serial_bridge import run_serial
SERVICE="6e400001-b5a3-f393-e0a9-e50e24dcca9e"
RX="6e400002-b5a3-f393-e0a9-e50e24dcca9e"
TX="6e400003-b5a3-f393-e0a9-e50e24dcca9e"

def is_display(device, advertisement, address):
    if address:
        return device.address.lower() == address.lower()
    name = (advertisement.local_name or device.name or "").lower()
    return name == "bluenrg" or name.startswith("tinybox-")


async def handle_buttons(dashboard, queue, refresh):
    while True:
        cmd, expires = await queue.get()
        if time.monotonic() >= expires:
            continue
        try:
            await asyncio.to_thread(dashboard.command, cmd)
            refresh.set()
        except SpotifyCommandTimeout as e:
            print(str(e), flush=True)
        except Exception as e:
            print("Command failed:", type(e).__name__, flush=True)


async def run(dashboard, address, settings, debug=False):
    while True:
        try:
            print("Scanning for TinyBox...",flush=True)
            device=await BleakScanner.find_device_by_filter(lambda d,a: is_display(d,a,address),timeout=12)
            if not device:
                await asyncio.sleep(3);continue
            async with BleakClient(device) as client:
                print("Connected to TinyBox", flush=True)
                if debug:
                    print("Device:", device.address, flush=True)
                service=client.services.get_service(SERVICE)
                if not service:raise RuntimeError("UART service missing")
                chars=service.characteristics
                rx=next(c for c in chars if c.uuid in (RX,TX) and any(p in c.properties for p in ("write","write-without-response")))
                tx=next(c for c in chars if c.uuid in (RX,TX) and "notify" in c.properties)
                queue=asyncio.Queue(maxsize=10)
                def notify(_,data):
                    cmd=bytes(data).rstrip(b"\0\r\n").decode("ascii","ignore")
                    if cmd in COMMANDS and not queue.full():
                        queue.put_nowait((cmd, time.monotonic() + SPOTIFY_COMMAND_TIMEOUT))
                await client.start_notify(tx,notify)
                refresh = asyncio.Event()
                buttons = asyncio.create_task(handle_buttons(dashboard, queue, refresh))
                try:
                    while client.is_connected:
                        refresh.clear()
                        frame_started = time.monotonic()
                        packets=await asyncio.to_thread(dashboard.packets)
                        next_delay = dashboard.next_refresh_delay(settings)
                        for packet in packets:
                            await client.write_gatt_char(rx,packet.encode("ascii"),response="write" in rx.properties)
                            await asyncio.sleep(.15)
                        if debug:
                            print(" | ".join(packets), flush=True)
                        remaining = next_delay - (time.monotonic() - frame_started)
                        if remaining > 0:
                            with suppress(asyncio.TimeoutError):
                                await asyncio.wait_for(refresh.wait(), timeout=remaining)
                finally:
                    buttons.cancel()
                    with suppress(asyncio.CancelledError):
                        await buttons
        except Exception as e:
            print("BLE error:", type(e).__name__, flush=True)
            if debug:
                print(str(e)[:150], flush=True)
            await asyncio.sleep(4)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--spotify", action=argparse.BooleanOptionalAction, help="Override automatic Spotify setup")
    p.add_argument("--auth-only",action="store_true")
    p.add_argument("--setup", action="store_true", help="Create the local config and .env files")
    p.add_argument("--address", help="Override TINYBOX_ADDRESS")
    transport = p.add_mutually_exclusive_group()
    transport.add_argument("--ble", action="store_true", help="Use Bluetooth instead of USB")
    transport.add_argument("--port", help="Use a specific USB serial port, for example COM3")
    p.add_argument("--debug", action="store_true", help="Print BLE addresses, display contents and detailed errors; may contain private data")
    args=p.parse_args()
    if args.port and args.address:
        p.error("--port and --address select different transports")
    prepare_desktop_files()
    if args.setup:
        print("Edit backend/config.json to choose screens and .env to set optional integrations.")
        sys.exit(0)
    settings = config()
    if args.auth_only:
        spotify_auth(spotify_client_id(settings), interactive=True)
        print("Spotify cache saved in backend/.spotify-token-cache")
    else:
        sp = spotify_for_startup(args.spotify, settings, interactive=True)
        address = args.address if args.address is not None else env_value("TINYBOX_ADDRESS")
        dashboard = Dashboard(sp, settings)
        dashboard.start_background()
        try:
            if args.ble or args.address:
                asyncio.run(run(dashboard, address, settings, debug=args.debug))
            else:
                asyncio.run(run_serial(dashboard, args.port or env_value("TINYBOX_PORT"), settings, args.debug, handle_buttons))
        except KeyboardInterrupt:
            pass
        finally:
            dashboard.close()
