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

Build the companion project under android/ using Android Studio or the GitHub Actions APK artifact once the build is green. Download and extract the artifact ZIP. Install the debug APK from a trusted build using adb install -r PATH_TO_APK.

If the phone's LCD is faulty, use https://github.com/Genymobile/scrcpy after USB debugging has been authorized. Check adb devices first. An unauthorized device requires approval on the handset; no bypass is provided.

Turn on Bluetooth, stop the PC bridge and disconnect scanners. Find the BLE address from the PC bridge's Connected line or nRF Connect on Android. Enter it and the local bridge key into TinyBox. Approve Bluetooth and notification permissions and tap Start. Check the persistent notification and OLED. If address changes after a power cycle, rescan and update it.

## Enable Spotify

Use the PC authorization flow documented in README. Copy backend/.spotify-token-cache over SSH privately to the same relative path on the phone. For private repositories or credentials, use your own existing authenticated Git/SSH access. Do not commit the cache. In the phone terminal:

    chmod 600 backend/.spotify-token-cache
    export SPOTIPY_CLIENT_ID="your-client-id"
    .venv/bin/python backend/tinybox.py --spotify

Stop the existing backend before launching this one. If the cache is invalid, authorize on the PC again. The same developer application and Client ID must be used.

## Persistent service

For initial testing use a dedicated tmux session, separate from Hermes:

    tmux new -s tinybox
    cd ~/TinyBox
    .venv/bin/python backend/tinybox.py --spotify

Detach with Ctrl+B then D. Reattach with tmux attach -t tinybox. A tmux session does not survive a reboot or guarantee Android won't kill the process. Configure unrestricted battery usage for Termux and TinyBox where available, and supervise separately after proving the setup. Start the Android app from the foreground after reboot. Automatic boot startup is not implemented.

Useful diagnostics: adb logcat -s TinyBox and the backend terminal. Do not share tokens or the bridge key in logs. PC no longer required after setup.
