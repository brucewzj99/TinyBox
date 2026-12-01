# Hermes deployment handoff

Ask Hermes to inspect its existing Termux / Ubuntu environment, clone this repository in a separate directory, create a Python virtual environment, install backend/requirements.txt, and run backend/tinybox.py in test mode. Verify the loopback API with the local bridge key. Do not change the existing Hermes service or install global packages.

The companion APK is installed separately using adb from a trusted machine. It must be started with permissions granted and the BLE address and backend key entered; Hermes does not automatically gain Android Bluetooth permissions from proot.

After test mode succeeds, copy the Spotify PKCE token cache privately from the PC and configure SPOTIPY_CLIENT_ID outside Git. Run the backend in a dedicated tmux session or your own supervisor. Never put credentials in Git, prompts, screenshots or public logs.

For custom status display, have a local trusted collector write backend/status.json atomically. Example in Python:

    import json, time
    from pathlib import Path
    path = Path.home() / "TinyBox/backend/status.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"header":"HERMES","title":"Online","subtitle":"Agent healthy","detail":"Local monitor","updated_at":time.time()}))
    temp.replace(path)

This is an example only: determine real agent status with a read-only check before writing it. Do not fabricate actual health or quota data. Codex/Hermes collectors are not implemented in this version.
