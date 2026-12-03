# TinyBox transport protocol

## USB serial

The USB firmware uses the TinyZero native serial port at 115200 baud. The desktop bridge sends `HELLO:TINYBOX` followed by a newline and waits for `TINYBOX:USB:1` before sending screen data. Each of the five fields described below is an ASCII line terminated with `\n` (optional `\r` before it); lines are at most 20 bytes before the terminator. The device returns button commands and `FRAME_OK` as newline-terminated lines. It discards oversized lines and resets its pending frame. The desktop bridge sends fields 10 ms apart and keeps sending complete frames to maintain the existing 30-second no-data timeout. The port must be opened with DTR asserted.

## Bluetooth

The firmware advertises as `TinyBox-XXXXXXXX` using a stable ID derived from the TinyZero. Nordic UART service 6e400001-b5a3-f393-e0a9-e50e24dcca9e. Find write and notify characteristics by properties among UUIDs ending in 0002/0003 (full UUID uses the same base as service). The STBLE shield uses write without response. Pace packets 150 ms apart.

Every write is one ASCII message of at most 20 bytes: H:header, T:title, U:subtitle, A:detail, P:state+three-digit progress (e.g. P:1050). Send in that order, including empty U or A fields. P commits a frame only after all four fields arrive in order within 1.2 seconds. The OLED keeps the previous frame when packets are incomplete. A new H starts a new frame, and disconnect clears pending data. The host limits text to 13 characters for display (header 9). Keep secrets off the display.

The opt-in `gif` screen sends the ordinary frame `H:GIF`, `T:Animation`, `U:On TinyScreen`, `A:`, `P:0000`. Firmware treats this as a local animation selector. Repeated complete frames keep the page alive without restarting it; a different page, disconnect or no-data timeout stops playback. No binary image packets or transport changes are needed. Older firmware displays the text instead.

### Widget layout extension (W2)

Custom layouts use the same five packets and 20-byte limit. For a split layout, the header is `W2H1SPWE` (horizontal, battery on, Spotify and weather); `W2V0CPRA` is vertical, battery off, CPU and RAM. T/U contain the two compact primary values; A contains two auxiliary values separated by `|` (maximum eight characters each); P carries Spotify playback state/progress if present. Weather's auxiliary value starts with a single icon category followed by a compact high/low reading. Full layouts use normal preset frames, with an optional `W2F0` header prefix to hide the battery. Weather full-screen uses P for WMO weather code, 100 for unknown. GIF is full-screen only.

Update the firmware and host together for the new renderers. The existing Android and desktop bridges relay the same five packets unchanged. Old firmware cannot interpret the W2 layout fields but continues to render legacy presets.

New firmware emits BTN_UL, BTN_UR, BTN_LL, BTN_LR for the four physical buttons; the host maps them through config.json. Legacy NEXT, PREV, TOGGLE, REFRESH, PAGE_NEXT and PAGE_PREV remain accepted. All commands allow an optional trailing NUL. Update Android APK, host and firmware together. With no buttons map the host reproduces legacy context-sensitive controls.

`FRAME_OK` is an optional notification after the firmware draws a complete frame. Android uses it to distinguish a completed GATT write from a displayed frame. The Android app handles the notification locally.

The Android local API uses `GET /packets` for frames (plus an optional `next_poll_ms` hint, bounded to 1–25 seconds; older Android clients ignore it) and `POST /command` with a body such as `{"command":"PAGE_NEXT"}` for buttons. Both require `Authorization: Bearer <local key>` and the server binds to `127.0.0.1:8765`. A Spotify command deadline returns HTTP 504. A timed-out command may already have reached Spotify, so the bridges leave retry decisions to the user.
