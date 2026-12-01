"""Desktop BLE transport. Windows/macOS/Linux with compatible BLE adapter."""
import argparse
import asyncio
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from dashboard import Dashboard, COMMANDS, spotify_auth
from bleak import BleakClient, BleakScanner
SERVICE="6e400001-b5a3-f393-e0a9-e50e24dcca9e"
RX="6e400002-b5a3-f393-e0a9-e50e24dcca9e"
TX="6e400003-b5a3-f393-e0a9-e50e24dcca9e"

async def run(dashboard, address):
    while True:
        try:
            print("Scanning for BlueNRG...",flush=True)
            device=await BleakScanner.find_device_by_filter(lambda d,a: d.address.lower()==address.lower() if address else (a.local_name or d.name or "").lower()=="bluenrg",timeout=12)
            if not device:
                await asyncio.sleep(3);continue
            async with BleakClient(device) as client:
                print("Connected:",device.address,flush=True)
                service=client.services.get_service(SERVICE)
                if not service:raise RuntimeError("UART service missing")
                chars=service.characteristics
                rx=next(c for c in chars if c.uuid in (RX,TX) and any(p in c.properties for p in ("write","write-without-response")))
                tx=next(c for c in chars if c.uuid in (RX,TX) and "notify" in c.properties)
                queue=asyncio.Queue(maxsize=10)
                def notify(_,data):
                    cmd=bytes(data).rstrip(b"\0\r\n").decode("ascii","ignore")
                    if cmd in COMMANDS and not queue.full():queue.put_nowait(cmd)
                await client.start_notify(tx,notify)
                while client.is_connected:
                    packets=await asyncio.to_thread(dashboard.packets)
                    for packet in packets:
                        await client.write_gatt_char(rx,packet.encode("ascii"),response="write" in rx.properties)
                        await asyncio.sleep(.15)
                    print(" | ".join(packets),flush=True)
                    try:cmd=await asyncio.wait_for(queue.get(),timeout=2)
                    except asyncio.TimeoutError:continue
                    try:await asyncio.to_thread(dashboard.command,cmd)
                    except Exception as e:print("Command failed:",type(e).__name__,flush=True)
        except Exception as e:
            print("BLE error:",type(e).__name__,str(e)[:150],flush=True)
            await asyncio.sleep(4)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--spotify",action="store_true")
    p.add_argument("--auth-only",action="store_true")
    p.add_argument("--address",default=os.getenv("TINYBOX_ADDRESS",""))
    args=p.parse_args()
    sp=spotify_auth(interactive=True) if args.spotify or args.auth_only else None
    if not args.auth_only:
        try:asyncio.run(run(Dashboard(sp),args.address))
        except KeyboardInterrupt:pass
    else:print("Spotify cache saved in backend/.spotify-token-cache")
