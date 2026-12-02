# TinyBox

A Bluetooth desk dashboard built for **TinyCircuits TinyZero + TinyScreen**. Run the TinyBox bridge on the PC you want to monitor. The display can show that PC's CPU and RAM, local time, Codex quota, Spotify playback, and custom status.

Inspired by [PhoneBox](https://github.com/ersinkoc/phonebox) and the author's earlier [GIF_for_TinyScreen](https://github.com/brucewzj99/GIF_for_TinyScreen). This is an independent implementation, not a PhoneBox fork or official TinyCircuits product.

> Development preview. The original Spotify-only prototype was hardware-tested by the owner. The multi-screen bridge and firmware still need end-to-end hardware validation.

![Sample TinyBox pages showing Clock, PC stats, Spotify, Codex quota, and custom status](docs/screens.svg)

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
7. Open firmware/TinyBox/TinyBox.ino. Verify the TinyBox and UART tabs appear. Click Verify then Upload. The OLED should show BLE WAIT and the display ID.

If the COM port is missing, try a data cable and the TinyZero recovery procedure (hold the underside button while switching on). Do not burn a new bootloader for ordinary uploads.

## Run TinyBox on your PC

1. Enable Bluetooth on the PC. If your phone is running the TinyBox bridge, tap **Stop bridge** in the phone app to release the display.
2. Double-click **start-windows.bat**. The launcher installs dependencies and creates `backend/config.json` and `.env` if needed. The bridge scans for TinyBox and reconnects automatically. Leave the terminal running and the PC awake for live updates.
3. A fresh setup lists all five screens. Edit the [screen list](#choose-your-screens) and restart the bridge to change what rotates.

To create the configuration files before connecting the display, run:

    start-windows.bat --setup

To target a particular device, run from the terminal:

    start-windows.bat --address AA:BB:CC:DD:EE:FF

On macOS or Linux, use `sh start-desktop.sh`. The same flags work there. Linux requires a functioning BlueZ BLE stack. These platforms are not yet validated.

### Run directly with Python

From the TinyBox repository folder on Windows:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop\bridge.py
```

On macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python desktop/bridge.py
```

With a virtual environment already active and the dependencies installed, run `python desktop/bridge.py`. The direct entry point creates the same starter config and `.env`. Append `--setup` to create them and exit, `--auth-only` for Spotify authorization, or `--address` followed by your display's BLE address to select it.

## Choose your screens

Open `backend/config.json` in a text editor. A fresh config lists all five screen keys in slideshow order. Remove keys to hide pages and reorder the array to change the sequence. If you already have a config, add any missing keys you want to show. The starter config looks like this:

```json
{
  "screens": ["clock", "host", "spotify", "codex", "status"],
  "auto_rotate": true,
  "rotation_seconds": 15,
  "display_refresh_seconds": 1,
  "codex": {
    "refresh_seconds": 60
  },
  "spotify": {
    "client_id_env": "SPOTIFY_CLIENT_ID"
  }
}
```

| Screen key | What it shows | Setup |
| --- | --- | --- |
| `clock` | Local time and date | Uses the PC's system clock |
| `host` | CPU and RAM usage | Uses the PC running the bridge |
| `spotify` | Track, artist, progress, and playback controls | [Spotify Client ID and authorization](#spotify-setup-optional) |
| `codex` | Remaining ChatGPT quota and next reset | [Install and sign in to Codex CLI](docs/codex.md) |
| `status` | The latest local alert or status update | [Status feed examples](docs/status.md) |

Set `auto_rotate` to `false` to change pages with the buttons only. Spotify is skipped until authorization is configured. Codex shows a setup message when its CLI is unavailable, and Status shows an idle message until a feed posts an update. If none of the configured screens are available, TinyBox shows the clock.

| Setting | What it controls |
| --- | --- |
| `rotation_seconds` | Time on each page. Defaults to 15 seconds, with a two-second minimum. |
| `display_refresh_seconds` | How often the PC sends a frame. Defaults to one second, with a one-second minimum. |
| `codex.refresh_seconds` | How often to check quota while the Codex page is visible. Defaults to 60 seconds, with a 30-second minimum for automatic checks. |

The Spotify page updates playback details every three seconds while visible and advances the progress bar between checks. Restart TinyBox after editing the configuration.

Top-left and top-right change tracks on Spotify and change pages elsewhere. Bottom-left toggles playback on Spotify and refreshes elsewhere. Bottom-right goes to the next page. The percentage at the top right is the TinyZero's estimated battery level.

## Spotify setup (optional)

Create a personal Web API application at https://developer.spotify.com/dashboard. Set **http://127.0.0.1:8888/callback** as the redirect URI and copy the Client ID. Spotify Premium, application access, and playback on a Spotify Connect device are required for playback control. The loopback callback runs during browser authorization. The bridge polls the Spotify Web API during normal use.

Keep `"spotify"` in the screen list and set the Client ID in the `.env` file in the project root:

    SPOTIPY_CLIENT_ID=your-client-id

Then authorize once on the desktop:

    start-windows.bat --auth-only

The Linux/macOS equivalent is `sh start-desktop.sh --auth-only`. This stores the PKCE token cache in `backend/.spotify-token-cache`. Keep that file private. Run the launcher normally after authorization.

The value of `spotify.client_id_env` in `backend/config.json` is the **name of the variable** in `.env`. You can change it to another name, such as `DESK_SPOTIFY_ID`, then use that name in `.env`. A variable set in the launcher's environment takes precedence over the file. The bridge skips the Spotify page if the ID or valid cache is missing. You can also use `--no-spotify` to skip it for a run. The desktop `--spotify` flag can open interactive authorization when the page is enabled.

## Optional Android host

Use the native Android BLE app and Python backend if you want the phone to host TinyBox. Its host page then reads the phone environment. See the [Android deployment guide](docs/android.md) and [connection diagram](docs/architecture.svg).

## Extend it

The Status page can show a short Telegram bot alert, a completed Hermes task, backup progress, or a failed build. A local script supplies the latest update through `backend/status.json`. [Try the Telegram-style example](docs/status.md)

## Troubleshooting and security

- BLE device missing: close competing bridges/scanners, check shield stack and power-cycle.
- **No bridge data** means BLE is connected but the OLED has received no complete frame for 30 seconds. On a PC, check the bridge terminal for BLE errors and confirm the computer is awake. On Android, refer to the [troubleshooting guide](docs/android.md#troubleshoot-no-bridge-data).
- **CLI missing** or **Usage unknown** on the Codex page means the bridge needs a reachable CLI or a signed-in account. The [Codex setup guide](docs/codex.md) includes a command to check quota without Bluetooth.
- Spotify 401/403: check app access, Premium and scopes; reauthorize if needed. 429: allow rate-limit backoff. If a control times out, check playback before pressing again.
- The BLE UART itself has no cryptographic authentication. Use on trusted premises; stop the bridge when not needed. Anyone nearby may connect to an unoccupied shield. Never send credentials over BLE.
- Battery voltage must be checked against a multimeter for your revision; USB charging affects readings.
- No direct internet access on the TinyZero. A powered host within BLE range is always required.

## Credits

PhoneBox by ersinkoc is the inspiration for the modular dashboard concept. TinyCircuits supplies the hardware, STBLE and TinyScreen libraries and original UART example. No PhoneBox source code is copied. TinyBox source licensing is separate from the vendor libraries; their own terms apply.

## Development

Run Python tests with `python -m unittest discover -s tests`. GitHub Actions runs the frame parser regression test, compiles the TinyZero firmware, and provides an Android debug APK. End-to-end hardware validation remains a release gate.
