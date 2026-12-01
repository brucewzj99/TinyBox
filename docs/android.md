# Android / OnePlus deployment

Development preview: Android bridge has not yet been tested on physical hardware. The phone must stay within BLE range. Termux/Ubuntu runs the Python API, and the native Android service handles BLE. Hermes is optional and independent.

## Backend

Clone the repository in your existing Ubuntu environment:

    git clone https://github.com/brucewzj99/TinyBox.git
    cd TinyBox
    python3 -m venv .venv
    .venv/bin/pip install -r backend/requirements.txt
    .venv/bin/python backend/tinybox.py

For the first test Spotify is disabled. Retrieve the local key with cat backend/.bridge-key. Verify the API with:

    curl -H "Authorization: Bearer $(cat backend/.bridge-key)" http://127.0.0.1:8765/packets

If running inside proot, verify loopback is shared with Android. Do not bind to 0.0.0.0 or forward the API publicly.

## Android app

Build the companion project under android/ using Android Studio, or download **TinyBox-Android-debug** from the GitHub Actions run for the same revision as the firmware and backend. Extract the artifact ZIP and install the debug APK using `adb install -r PATH_TO_APK`.

If the phone's LCD is faulty, use https://github.com/Genymobile/scrcpy after USB debugging has been authorized. Check adb devices first. An unauthorized device requires approval on the handset; no bypass is provided.

1. Turn on Bluetooth, stop the PC bridge and disconnect any BLE scanners already connected to the shield.
2. Open TinyBox and tap **Scan for TinyBox**. Grant Nearby Devices access on Android 12 or later. On Android 8–11, BLE scanning requires location permission and Location enabled.
3. Select the `TinyBox-XXXXXXXX` entry with the ID shown on the OLED. The service can rediscover that ID if the Bluetooth address changes. Older firmware appears as BlueNRG and reconnects by address.
4. Enter the local bridge key and tap **Save and start**. Allow notifications so you can see connection status. The OLED should show the clock within a few seconds of connecting.

On Android 8–11 the service can try the last known address when the OS restricts background scanning. If an older phone cannot reconnect after an address change, scan again with the app open.

## Hardware smoke test

With Spotify off, confirm the OLED shows the clock and that the buttons change pages. Lock the phone and check that frames keep arriving. Power-cycle the TinyZero and verify the bridge reconnects to the same display. Stop and restart the Python backend and check that the OLED recovers without relaunching the APK. After a phone reboot, start the backend and the APK service again before testing BLE.

## Enable Spotify

Use the PC authorization flow documented in README. Copy backend/.spotify-token-cache over SSH privately to the same relative path on the phone. For private repositories or credentials, use your own existing authenticated Git/SSH access. Do not commit the cache. In the phone terminal:

    chmod 600 backend/.spotify-token-cache
    export SPOTIPY_CLIENT_ID="your-client-id"
    .venv/bin/python backend/tinybox.py --spotify

Stop the existing backend before launching this one. If the cache is invalid, authorize on the PC again. The same developer application and Client ID must be used.

Check play/pause, previous and next with an active Spotify Connect device. The backend waits up to eight seconds for the result of a Spotify command. If a command times out, check playback before pressing again.

## Persistent service

For initial testing use a dedicated tmux session, separate from Hermes:

    tmux new -s tinybox
    cd ~/TinyBox
    .venv/bin/python backend/tinybox.py --spotify

Detach with Ctrl+B then D. Reattach with tmux attach -t tinybox. A tmux session does not survive a reboot or guarantee Android won't kill the process. Configure unrestricted battery usage for Termux and TinyBox where available, and supervise separately after proving the setup. Start the Android app from the foreground after reboot. Automatic boot startup is not implemented.

Useful diagnostics: adb logcat -s TinyBox and the backend terminal. Do not share tokens or the bridge key in logs. PC no longer required after setup.
