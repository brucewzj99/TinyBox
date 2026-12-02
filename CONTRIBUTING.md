# Contributing to TinyBox

Bug reports, documentation improvements, hardware testing, and code contributions are welcome. TinyBox is a development preview, so reports from real hardware are especially helpful.

## Before you start

For a bug, search existing issues and include the host OS, Python version, TinyZero and shield revisions, connection method, firmware revision, and steps to reproduce. For a larger feature or protocol change, open an issue to discuss the approach.

Use a fork or branch for your work. Open a pull request against the repository's default branch, describe the problem and solution, and include what you tested. If you based your work on a development branch, identify that branch in the pull request. Keep changes focused and preserve existing configuration files and protocol behavior where possible.

By submitting a contribution for inclusion, you agree to license your contribution under the [MIT License](LICENSE). Only contribute material you have the right to share. Vendor libraries and third-party assets retain their own terms.

## Development

Python 3.10 or later is required. From the repository root:

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\python.exe -m pip install -r requirements.txt
# macOS/Linux: .venv/bin/python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m compileall -q backend desktop firmware tests
```

Run the last two commands with the virtual environment's Python executable if it is not activated. Python tests use mocked external services and do not require a TinyScreen.

For firmware, follow the [flash instructions](README.md#quick-start-flash-the-display). Run `python firmware/prepare.py` to fetch the vendor UART companion tab before compiling. The [workflow](.github/workflows/ci.yml) also compiles the TinyZero sketch and runs the frame parser test. Hardware behavior should be reported separately from compilation.

For Android changes, follow [android/README.md](android/README.md) to build the debug APK. The desktop bridge is the primary deployment path, and the Android bridge remains available for phone-hosted setups.

## Changes affecting data or hardware

- Keep Bluetooth packet limits, frame ordering, and existing configuration behavior in mind when changing the firmware or bridge. Explain any compatibility or migration steps in the pull request.
- Describe new network requests, the information sent, and how users enable or disable them. Update [PRIVACY.md](PRIVACY.md) when applicable.
- Never include tokens, authorization caches, bridge keys, private session contents, or real personal messages in issues, tests, screenshots, or logs.
- Mention the device and operating system used for physical tests. A simulated test or a successful build does not establish hardware compatibility.
- Report security problems through the channel in [SECURITY.md](SECURITY.md).

## Checks

GitHub Actions runs Python tests on Windows and Ubuntu, compiles the TinyZero firmware, and builds the Android debug APK. List the checks you ran and identify any hardware or live provider checks that are still needed.
