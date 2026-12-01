# TinyBox

A tiny wireless personal dashboard built for **TinyCircuits TinyZero + TinyScreen**. Repurpose older hardware into a desk clock, Spotify controller, host monitor and extensible status display.

Inspired by [PhoneBox](https://github.com/ersinkoc/phonebox) and the author's earlier [GIF_for_TinyScreen](https://github.com/brucewzj99/GIF_for_TinyScreen). This is an independent implementation, not a PhoneBox fork or official TinyCircuits product.

> Development preview. The original Spotify-only prototype was hardware-tested by the owner. This multi-screen firmware and Android bridge still require integration testing.

![TinyBox hardware stack](docs/hardware.svg)

## Hardware

| Part | Reference |
| --- | --- |
| TinyZero processor | ASM2021 Rev5 |
| TinyScreen OLED shield | ASD2131 Rev5, 96 x 64, four buttons |
| ST BLE TinyShield | ASD2116 Rev1, BlueNRG-MS |
| USB data cable | Micro USB |
| Optional battery | Compatible 3.7 V LiPo, correct polarity and charging specification |

This targets the modular TinyZero setup, not the integrated TinyScreen+. See the [TinyZero tutorial](https://learn.tinycircuits.com/Processors/TinyZero_Setup_Tutorial/) and [BLE shield tutorial](https://learn.tinycircuits.com/Communication/Bluetooth-Low-Energy_TinyShield_Tutorial/).

With the power off and USB disconnected, align the keyed/marked stacking connectors, attach BLE shield above the processor and OLED above BLE. Do not force connectors. Connect USB and switch on. Battery is optional for a desktop display; verify battery charge-current rating and connector polarity before attaching. The diagram is conceptual, not a pinout.

![Two deployment options](docs/architecture.svg)

## Quick start: flash the display

1. Install [Arduino IDE](https://www.arduino.cc/en/software) and [Python 3.10+](https://www.python.org/downloads/).
2. In Arduino IDE Preferences, add this Boards Manager URL:

       https://files.tinycircuits.com/ArduinoBoards/package_tinycircuits_index.json

3. Install Arduino SAMD Boards and TinyCircuits SAMD Boards. Select TinyZero, then your COM port.
4. Install TinyScreen from Library Manager. Install the [official STBLE library ZIP](https://github.com/TinyCircuits/TinyCircuits-TinyShield-BLE-ASD2116/raw/2dcc1d42c2e63ca9d489355665cf2769600d94d8/examples/STBLE.zip) using Sketch > Include Library > Add .ZIP Library.
5. Download this repository using Code > Download ZIP and extract it.
6. In a terminal opened in the extracted folder run:

       python firmware/prepare.py

   Or copy the UART.ino tab from the official STBLE UARTPassThrough example into firmware/TinyBox. The upstream companion file is fetched separately rather than relicensed here.
7. Open firmware/TinyBox/TinyBox.ino. Verify the TinyBox and UART tabs appear. Click Verify then Upload. The OLED should show BLE WAIT and the ID you can use to select this display on Android.

If the COM port is missing, try a data cable and the TinyZero recovery procedure (hold the underside button while switching on). Do not burn a new bootloader for ordinary uploads.

## Quick start: Windows PC

1. Enable Bluetooth. Disconnect any phone BLE scanner connected to BlueNRG.
2. Double-click **start-windows.bat**. It creates an isolated virtual environment and installs dependencies.
3. The launcher enables Spotify when `SPOTIPY_CLIENT_ID` and an authorized token cache are available.
4. The bridge scans for TinyBox and reconnects automatically. Leave the terminal running. Older firmware advertises as BlueNRG.

To target a particular device, run from the terminal:

    start-windows.bat --address AA:BB:CC:DD:EE:FF

On macOS or Linux, use `sh start-desktop.sh`. Linux requires a functioning BlueZ BLE stack. These platforms are not yet validated.

## Spotify setup (optional)

Create a personal Web API application at https://developer.spotify.com/dashboard. Set **http://127.0.0.1:8888/callback** as the redirect URI and copy the Client ID. Spotify Premium, application access, and playback on a Spotify Connect device are required for playback control. The loopback callback runs during browser authorization. The bridge polls the Spotify Web API during normal use.

Authorize once on the desktop before connecting BLE:

    start-windows.bat --auth-only

The Linux/macOS equivalent is `sh start-desktop.sh --auth-only`. This stores the PKCE token cache in `backend/.spotify-token-cache`. Keep that file private.

Set `SPOTIPY_CLIENT_ID` in the environment running the bridge. For example, in Windows Command Prompt use `set "SPOTIPY_CLIENT_ID=your-client-id"` before running `start-windows.bat`. In a Unix shell use `export SPOTIPY_CLIENT_ID="your-client-id"`. Spotify starts automatically with a valid cache. Missing credentials leave the other screens running and `--no-spotify` disables Spotify for a test run. The desktop `--spotify` flag still starts interactive authorization.

## OnePlus / Android

Use the native Android BLE app and local Python backend, not desktop Bleak inside Termux/proot. See [Android deployment](docs/android.md). This keeps Hermes separate and requires no running PC after setup.

## Screens and controls

- Clock: local time/date.
- Spotify: title, artist, progress, previous, play/pause and next.
- Host: CPU/RAM where psutil works.
- Codex: remaining ChatGPT quota and the next reported reset, using the Codex CLI on the bridge host. Opt in through the screen list below.
- Status: external JSON feed for Hermes or other tools.
- Battery: approximate LiPo voltage-based percentage on all screens, not a calibrated fuel gauge.

Top-left / top-right = previous / next track on Spotify, previous / next page otherwise. Bottom-left = play/pause on Spotify, refresh otherwise. Bottom-right = next page. Screens rotate every 15 seconds by default.

Copy `backend/config.example.json` to `backend/config.json` to customize enabled pages and rotation. The array order is the page order. For example:

    {"screens":["clock","codex","spotify","host","status"],"auto_rotate":true,"rotation_seconds":15}

To use the Codex page, install the [Codex CLI](https://developers.openai.com/codex/cli) on the host running the bridge and sign in with ChatGPT. TinyBox reads quota through the local [Codex app server](https://developers.openai.com/codex/app-server) when the page is shown and refreshes at most once every five minutes. Use `TINYBOX_CODEX_BIN` if the executable is outside the bridge's PATH. Restart the bridge after editing config.

The OLED draws small built-in pixel icons next to the page titles. For long-lived use lower OLED brightness, turn off when not in use, and avoid leaving static content indefinitely.

## Extend it

A local producer can atomically write backend/status.json with fields header, title, subtitle, detail and updated_at (Unix seconds). The status page expires after 120 seconds. Example:

    {"header":"HERMES","title":"Online","subtitle":"Tasks: 3","detail":"No failures","updated_at":1733000000}

Use a current timestamp, not the example. Do not place secrets or private messages on a shared display. See [protocol](docs/protocol.md).

## Troubleshooting and security

- BLE device missing: close competing bridges/scanners, check shield stack and power-cycle.
- **No bridge data** means BLE is connected but the OLED has received no complete frame for 30 seconds. Use the detail on the OLED and the [Android troubleshooting table](docs/android.md#troubleshoot-no-bridge-data) to check the Python API and BLE writes separately.
- Spotify 401/403: check app access, Premium and scopes; reauthorize if needed. 429: allow rate-limit backoff. If a control times out, check playback before pressing again.
- The BLE UART itself has no cryptographic authentication. Use on trusted premises; stop the bridge when not needed. Anyone nearby may connect to an unoccupied shield. Never send credentials over BLE.
- Battery voltage must be checked against a multimeter for your revision; USB charging affects readings.
- No direct internet access on the TinyZero. A powered host within BLE range is always required.

## Credits

PhoneBox by ersinkoc is the inspiration for the modular dashboard concept. TinyCircuits supplies the hardware, STBLE and TinyScreen libraries and original UART example. No PhoneBox source code is copied. TinyBox source licensing is separate from the vendor libraries; their own terms apply.

## Development

Run Python tests with `python -m unittest discover -s tests`. GitHub Actions runs the frame parser regression test, compiles the TinyZero firmware, and provides an Android debug APK. End-to-end hardware validation remains a release gate.
