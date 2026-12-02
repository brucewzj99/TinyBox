# Hermes deployment handoff

Ask Hermes to inspect its existing Termux / Ubuntu environment, clone this repository in a separate directory, create a Python virtual environment, install backend/requirements.txt, and run backend/tinybox.py in test mode. Verify the loopback API with the local bridge key. Do not change the existing Hermes service or install global packages.

The companion APK is installed separately using adb from a trusted machine. It must be started with permissions granted and the BLE address and backend key entered; Hermes does not automatically gain Android Bluetooth permissions from proot.

After test mode succeeds, optionally copy the Spotify PKCE token cache privately from the PC and set `SPOTIFY_CLIENT_ID` in the backend process environment. The variable name follows `spotify.client_id_env` in the configuration. A normal backend start enables Spotify when the ID and cache are available. Run the backend in a dedicated tmux session or your own supervisor. Keep credentials out of Git, prompts, screenshots and public logs.

For custom status display, have a local trusted collector write backend/status.json atomically. Example in Python:

    import json, time
    from pathlib import Path
    path = Path.home() / "TinyBox/backend/status.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"header":"HERMES","title":"Online","subtitle":"Agent healthy","detail":"Local monitor","updated_at":time.time()}))
    temp.replace(path)

Determine real Hermes status with a read-only check before writing it. For Codex quota, enable the separate `codex` page in the [screen list](../README.md#choose-your-screens) and sign in to the Codex CLI on the bridge host.
