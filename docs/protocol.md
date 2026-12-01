# TinyBox BLE protocol

Nordic UART service 6e400001-b5a3-f393-e0a9-e50e24dcca9e. Find write and notify characteristics by properties among UUIDs ending in 0002/0003 (full UUID uses the same base as service). The tested STBLE shield uses write without response. Pace packets at least 100–150 ms apart.

Every write is one ASCII message of at most 20 bytes: H:header, T:title, U:subtitle, A:detail, P:state+three-digit progress (e.g. P:1050). Send in that order. P commits a frame. Text limited to 13 characters for display (header 9); no secrets. Older firmware ignores H and does not support dashboard navigation.

Notifications: NEXT, PREV, TOGGLE, REFRESH, PAGE_NEXT, PAGE_PREV, optional trailing NUL. The bridge accepts only these. Spotify commands are ignored outside Spotify mode.

Android local API: GET /packets returns {"packets":[...]}; POST /command accepts {"command":"PAGE_NEXT"}. Both require Authorization: Bearer <local key>. Bind to 127.0.0.1:8765 only. This API is not an internet service.
