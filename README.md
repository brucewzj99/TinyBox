# TinyBox

A USB or Bluetooth desk dashboard built for **TinyCircuits TinyZero + TinyScreen**. Run the TinyBox bridge on the PC you want to monitor. The display can show that PC's CPU and RAM, local time, Codex quota, Spotify playback, and custom status.

Inspired by [PhoneBox](https://github.com/ersinkoc/phonebox).

[![TinyBox checks](https://github.com/brucewzj99/TinyBox/actions/workflows/ci.yml/badge.svg)](https://github.com/brucewzj99/TinyBox/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> Development preview. The original Spotify-only prototype was hardware-tested by the owner. The multi-screen bridge and firmware still need end-to-end hardware validation.

![Sample TinyBox pages showing Clock, PC stats, Spotify, Codex quota, and custom status](docs/screens.svg)

![TinyBox hardware stack for Bluetooth](docs/hardware.svg)

## Hardware

| Part | Reference |
| --- | --- |
| TinyZero processor | ASM2021 Rev5 |
| TinyScreen OLED shield | ASD2131 Rev5, 96 x 64, four buttons |
| Optional ST BLE TinyShield | ASD2116 Rev1, BlueNRG-MS; required only for Bluetooth |
| USB data cable | Micro USB |
| Optional battery | Compatible 3.7 V LiPo, correct polarity and charging specification |

This targets the modular TinyZero setup, not the integrated TinyScreen+. See the [TinyZero tutorial](https://learn.tinycircuits.com/Processors/TinyZero_Setup_Tutorial/) and [BLE shield tutorial](https://learn.tinycircuits.com/Communication/Bluetooth-Low-Energy_TinyShield_Tutorial/).

For USB, stack the OLED on the TinyZero and connect a USB data cable to the PC. For Bluetooth, stack the BLE shield between them as shown. Switch off and disconnect USB before changing the stack; align the keyed/marked connectors and do not force them. Battery is optional for a desktop display; verify battery charge-current rating and connector polarity before attaching. The diagram is conceptual, not a pinout.

## Quick start: flash the display

1. Install [Arduino IDE](https://www.arduino.cc/en/software) and [Python 3.10+](https://www.python.org/downloads/).
2. In Arduino IDE Preferences, add this Boards Manager URL:

       https://files.tinycircuits.com/ArduinoBoards/package_tinycircuits_index.json

3. Install Arduino SAMD Boards and TinyCircuits SAMD Boards. Select TinyZero, then your COM port.
4. Install TinyScreen from Library Manager.
5. Download this repository using Code > Download ZIP and extract it.
6. For USB, generate the separate USB sketch from a terminal in the repository:

       python firmware/prepare_usb.py

7. Open `firmware/TinyBoxUSB/TinyBoxUSB.ino`, then click Verify and Upload. Run the preparation command again after updating firmware or changing the custom GIF.

For Bluetooth instead, install the [official STBLE library ZIP](https://github.com/TinyCircuits/TinyCircuits-TinyShield-BLE-ASD2116/raw/2dcc1d42c2e63ca9d489355665cf2769600d94d8/examples/STBLE.zip), run `python firmware/prepare.py`, and upload `firmware/TinyBox/TinyBox.ino` with its UART tab. The separately downloaded vendor UART file is not included in this repository. The Android bridge requires this Bluetooth firmware.

If the COM port is missing, try a data cable and the TinyZero recovery procedure (hold the underside button while switching on). Do not burn a new bootloader for ordinary uploads.

## Run TinyBox on your PC

1. Connect the flashed TinyZero to the PC with a USB data cable. Close Arduino Serial Monitor and stop any other program using its port.
2. Double-click **start-windows.bat**. The launcher installs dependencies and creates `backend/config.json` and `.env` if needed. The bridge detects a single TinyZero, verifies its firmware, and reconnects automatically. Leave the terminal running and the PC awake for live updates.
3. A fresh setup lists all available screens. Edit the [screen list](#choose-your-screens) and restart the bridge to change what rotates.

To create the configuration files before connecting the display, run:

    start-windows.bat --setup

If multiple TinyCircuits devices are connected or automatic detection cannot find the display, select the port shown in Arduino IDE or Device Manager:

    start-windows.bat --port COM3

For the Bluetooth firmware, use `start-windows.bat --ble`, optionally adding `--address AA:BB:CC:DD:EE:FF`. On macOS or Linux, use `sh start-desktop.sh` with the same flags. Bluetooth on Linux requires a functioning BlueZ stack. These platforms are not yet validated.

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

With a virtual environment already active and the dependencies installed, run `python desktop/bridge.py`. The direct entry point creates the same starter config and `.env`. Append `--setup` to create them and exit, `--auth-only` for Spotify authorization, `--port` to select a USB port, or `--ble` to use Bluetooth.

## Visual configurator

Open [docs/configurator/index.html](docs/configurator/index.html) from the cloned repository in your browser. Import your existing `backend/config.json`, add and reorder screens, configure full/top-bottom/left-right layouts, preview widgets and choose timings. Export the complete JSON or save to the opened file in browsers that support file access. The editor works locally without sending configuration data anywhere. Restart the bridge after saving, and use the updated firmware for custom layouts. See [layout guide](docs/layouts.md).

## Choose your screens

Open `backend/config.json` in a text editor. A fresh config lists all screen keys in slideshow order. Remove keys to hide pages and reorder the array to change the sequence. If you already have a config, add any missing keys you want to show. The starter config includes suggested per-screen durations. The GIF page is opt-in; add `gif` to the screen list to enable it. Set `screen_rotation_seconds` to `{}` to use the same duration for every screen. The starter config looks like this:

```json
{
  "screens": [
    "clock",
    "host",
    "spotify",
    "codex",
    "claude",
    "agents",
    "weather",
    "status"
  ],
  "auto_rotate": true,
  "rotation_seconds": 15,
  "screen_rotation_seconds": {
    "clock": 9,
    "host": 5,
    "spotify": 30,
    "codex": 5,
    "claude": 5,
    "agents": 5,
    "weather": 5,
    "status": 10,
    "gif": 30,
    "morning": 10,
    "system_monitor": 5,
    "music_weather": 9
  },
  "screen_refresh_seconds": {
    "clock": 1,
    "host": 3,
    "spotify": 3,
    "codex": 10,
    "claude": 5,
    "agents": 5,
    "weather": 10,
    "status": 5,
    "gif": 3
  },
  "codex": {
    "refresh_seconds": 60
  },
  "weather": {
    "latitude": 1.3521,
    "longitude": 103.8198,
    "refresh_seconds": 900
  },
  "spotify": {
    "client_id_env": "SPOTIFY_CLIENT_ID",
    "refresh_seconds": 3
  },
  "layouts": {
    "morning": {
      "layout": "horizontal",
      "widgets": [
        "clock",
        "weather"
      ],
      "show_battery": true
    },
    "system_monitor": {
      "layout": "vertical",
      "widgets": [
        "cpu",
        "ram"
      ],
      "show_battery": true
    },
    "music_weather": {
      "layout": "horizontal",
      "widgets": [
        "spotify",
        "weather"
      ],
      "show_battery": true
    }
  },
  "show_battery": true,
  "buttons": {
    "upper_left": "previous",
    "upper_right": "next",
    "lower_left": "lock",
    "lower_right": "shortcut",
    "shortcut_screen": "clock",
    "shortcut_seconds": 10
  }
}
```

| Screen key | What it shows | Setup |
| --- | --- | --- |
| `clock` | Local time and date | Uses the PC's system clock |
| `host` | CPU and RAM usage | Uses the PC running the bridge |
| `spotify` | Track, artist, progress, and playback controls | [Spotify Client ID and authorization](#spotify-setup-optional) |
| `codex` | Remaining ChatGPT quota and next reset | [Install and sign in to Codex CLI](docs/codex.md) |
| `claude` | Claude process count and optional local usage status | See [Agent activity](#agent-activity-and-weather) |
| `agents` | Local Codex and Claude process counts | Uses psutil on the PC |
| `weather` | Current temperature, today's high/low and rain probability | Internet connection |
| `status` | The latest local alert or status update | [Status feed examples](docs/status.md) |
| `gif` | Full-screen looping animation (opt-in) | [GIF setup](docs/gif.md) |

Set `auto_rotate` to `false` to change pages with the buttons only. Spotify is skipped until authorization is configured. Codex shows a setup message when its CLI is unavailable, and Status shows an idle message until a feed posts an update. If none of the configured screens are available, TinyBox shows the clock.

| Setting | What it controls |
| --- | --- |
| `rotation_seconds` | Default time on each page (15 seconds, minimum 2). |
| `screen_rotation_seconds` | Optional per-screen dwell-time overrides, in seconds. Leave empty to use the same duration for every screen. Unlisted or invalid overrides use the global duration. |
| `screen_refresh_seconds` | How often each visible screen is sent to the TinyScreen. Defaults are clock 1s, host 3s, Spotify 3s, Codex 10s, and status 5s. Values are limited to 1–25 seconds. |
| `spotify.refresh_seconds` | How often to request playback from Spotify while its page is visible. Defaults to 3 seconds, with a 3-second minimum. |
| `codex.refresh_seconds` | How often to check Codex quota while its page is visible. Defaults to 60 seconds, with a 30-second minimum for automatic checks. |

For example, to show weather for 5 seconds, Spotify for 30 seconds and GIF for 60 seconds, while leaving other screens at 15 seconds:

```json
{
  "rotation_seconds": 15,
  "screen_rotation_seconds": {
    "weather": 5,
    "spotify": 30,
    "gif": 60
  }
}
```

Merge these fields into your existing configuration. Rotation controls how long a page stays visible; refresh controls how often its data is updated. Manual navigation resets the dwell timer. With `auto_rotate: false`, dwell times are ignored. Desktop and updated Android bridges follow the backend's timing, subject to BLE transfer latency and Android scheduling.

Recommended starting ranges are clock 1 second, host 2–5 seconds, Spotify 3–10 seconds, Codex display 5–15 seconds, and status 2–10 seconds. Spotify API requests and Codex quota checks use their separate settings. Page rotation and button presses can trigger an earlier screen update. Existing `display_refresh_seconds` configurations continue to apply to every screen until you add `screen_refresh_seconds`. Restart TinyBox after editing the configuration.

The first two detail lines use larger type. A third line in smaller type carries details such as artist or reset time. Long text is shortened to fit the 96-pixel-wide screen.

## GIF animation (optional)

Add `gif` to the `screens` list and restart the bridge. The firmware plays an included pixel animation or a custom GIF converted and flashed onto the TinyZero. Playback is local to the OLED: the host only selects the page, so no image data is streamed over Bluetooth. See [GIF setup](docs/gif.md) for conversion, flash instructions and limits.

## Agent activity and weather

The Agents page counts processes named `codex` and `claude` running on the bridge PC. It is an approximate local process count. Processes may represent idle or background services, and cloud sessions, other machines, WSL, and differently named launchers may not be counted. The Claude page shows the local Claude process count. An optional local producer can write `backend/claude-status.json` with `title`, `detail`, and a current `updated_at` timestamp to show usage or status supplied by that producer. Without a producer, the page says **Usage unknown**.

Weather defaults to Singapore. Change `weather.latitude` and `weather.longitude` to another location. The bridge fetches current conditions and today's forecast from [Open-Meteo](https://open-meteo.com/), which receives those coordinates. Forecast data defaults to a 15-minute refresh, with a 5-minute minimum. `screen_refresh_seconds.weather` only controls how often the saved reading is sent to the display. Weather and Codex are prefetched while their pages are hidden; failed weather requests retain the previous successful reading (marked with an asterisk) and retry after 60 seconds. Weather data by Open-Meteo, [CC BY 4.0](https://open-meteo.com/en/terms).

The example button mapping uses top-left / top-right for previous / next screen, bottom-left to lock or unlock rotation, and bottom-right to open a configurable shortcut temporarily. Existing configurations without a button map retain the legacy contextual controls. Configure the buttons and global battery visibility in the visual editor. The percentage at the top right is the TinyZero's estimated battery level.

## Spotify setup (optional)

Create a personal Web API application at https://developer.spotify.com/dashboard. Set **http://127.0.0.1:8888/callback** as the redirect URI and copy the Client ID. Spotify Premium, application access, and playback on a Spotify Connect device are required for playback control. The loopback callback runs during browser authorization. The bridge polls the Spotify Web API during normal use.

Keep `"spotify"` in the screen list and set the Client ID in the `.env` file in the project root:

    SPOTIFY_CLIENT_ID=your-client-id

Then authorize once on the desktop:

    start-windows.bat --auth-only

The Linux/macOS equivalent is `sh start-desktop.sh --auth-only`. This stores the PKCE token cache in `backend/.spotify-token-cache`. Keep that file private. Run the launcher normally after authorization.

The value of `spotify.client_id_env` in `backend/config.json` is the **name of the variable** in `.env`. You can change it to another name, such as `DESK_SPOTIFY_ID`, then use that name in `.env`. A variable set in the launcher's environment takes precedence over the file. The bridge skips the Spotify page if the ID or valid cache is missing. You can also use `--no-spotify` to skip it for a run. The desktop `--spotify` flag can open interactive authorization when the page is enabled. Add `--debug` to print BLE addresses, display packets and detailed errors for troubleshooting; these may contain personal data, so do not share debug output without reviewing it.

## Optional Android host

Use the native Android BLE app and Python backend if you want the phone to host TinyBox. Its host page then reads the phone environment. See the [Android deployment guide](docs/android.md) and [connection diagram](docs/architecture.svg).

## Extend it

The Status page is a place for one short message from another program. For example, a script can show “HERMES / Task done / Report ready”. A local script must write each update to `backend/status.json`. Without one, the page shows an idle message. Telegram alerts need a separate producer or relay. Remove `status` from the screen list if you do not use it. [Try the Telegram-style example](docs/status.md)

## Troubleshooting and security

- USB device missing: use a data cable, close Serial Monitor or other programs using the port, and select the port with `--port` if needed. A missing TinyBox handshake can mean the wrong port or firmware is selected.
- BLE device missing: close competing bridges/scanners, check shield stack and power-cycle.
- **No bridge data** means the host is connected but the OLED has received no complete frame for 30 seconds. Check the bridge terminal and confirm the computer is awake. On Android, refer to the [troubleshooting guide](docs/android.md#troubleshoot-no-bridge-data).
- **CLI missing** or **Usage unknown** on the Codex page means the bridge needs a reachable CLI or a signed-in account. The [Codex setup guide](docs/codex.md) includes a command to check quota without Bluetooth.
- Spotify 401/403: check app access, Premium and scopes; reauthorize if needed. 429: allow rate-limit backoff. If a control times out, check playback before pressing again.
- The BLE UART itself has no cryptographic authentication. Use on trusted premises; stop the bridge when not needed. Anyone nearby may connect to an unoccupied shield. Never send credentials over BLE.
- Battery voltage must be checked against a multimeter for your revision; USB charging affects readings.
- No direct internet access on the TinyZero. A powered host connected by USB or within BLE range is always required.

## Credits

PhoneBox by ersinkoc inspired the dashboard concept. TinyCircuits supplies the hardware, STBLE and TinyScreen libraries and original UART example. The separately downloaded vendor libraries and UART example are governed by their respective terms. Weather data is provided by [Open-Meteo](https://open-meteo.com/).

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing, [PRIVACY.md](PRIVACY.md) for data flows, and [SECURITY.md](SECURITY.md) for reporting vulnerabilities. TinyBox source and documentation are available under the [MIT License](LICENSE).

## Development

Run Python tests with `python -m unittest discover -s tests`. GitHub Actions runs the frame parser regression test, compiles the TinyZero firmware, and provides an Android debug APK. End-to-end hardware validation remains a release gate.
