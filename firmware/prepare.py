"""Fetch the official STBLE UART companion tab, without modifying installed libraries."""
from pathlib import Path
from urllib.request import urlopen
URL = "https://raw.githubusercontent.com/TinyCircuits/TinyCircuits-TinyShield-BLE-ASD2116/2dcc1d42c2e63ca9d489355665cf2769600d94d8/examples/STBLE/examples/UARTPassThrough/UART.ino"
path = Path(__file__).resolve().parent / "TinyBox" / "UART.ino"
if path.exists():
    print("UART.ino already exists; leaving unchanged.")
else:
    with urlopen(URL, timeout=30) as response:
        data = response.read()
    if b"BLEsetup" not in data:
        raise SystemExit("Unexpected upstream file.")
    path.write_bytes(data)
    print("Created", path)
