# Custom layouts and configurator

Open `docs/configurator/index.html` locally in a browser. The editor uses sample readings, does not access Spotify or other accounts, and does not upload files. Use Import to load your existing complete `backend/config.json`; Save updates the selected file on supported browsers after permission, or Download exports the full file. Unknown configuration fields are preserved. Copy the exported file to the backend and restart the host. Custom layouts require the updated firmware. GitHub Pages can optionally serve the editor from the repository's main /docs directory; deployment is not required.

A screen name in `screens` can be a built-in preset or a custom key in `layouts`:

```json
{
  "screens": ["morning", "music_weather", "system_monitor", "gif"],
  "auto_rotate": true,
  "rotation_seconds": 15,
  "screen_rotation_seconds": {
    "morning": 10,
    "music_weather": 9,
    "system_monitor": 5,
    "gif": 30
  },
  "layouts": {
    "morning": {"layout": "horizontal", "widgets": ["clock", "weather"]},
    "music_weather": {"layout": "horizontal", "widgets": ["spotify", "weather"], "show_battery": true},
    "system_monitor": {"layout": "vertical", "widgets": ["cpu", "ram"], "show_battery": false}
  }
}
```

Merge this example into your existing config, rather than removing weather or Spotify settings. A layout name must be unique and cannot replace a built-in name. Use `full` for one widget, `horizontal` for top/bottom, or `vertical` for left/right. Widgets: clock, weather, Spotify, host, CPU, RAM, Codex, Claude, agents, status, rain and GIF (lowercase keys). GIF is full-screen only, and split layouts may contain only one Spotify widget. Invalid layouts are skipped; if no usable screens remain, the clock is shown. Spotify within a custom layout shows a disconnected state if not authorized.

Durations are per screen name in seconds, with a global fallback. Empty the per-screen map for uniform timing. Screen refresh is independent; split layouts default to the fastest refresh of their widgets unless overridden by name. Manual navigation ignores the automatic rotation settings. Bottom-right advances; other music buttons control Spotify on any layout containing it. Compact widgets deliberately show fewer details. Battery display is optional for custom layouts (GIF always hides it).

Weather and Codex data are prefetched at bridge startup, including widgets on hidden custom layouts. Weather failures preserve the last successful readings and retry in 60 seconds. The weather icon uses current WMO conditions; rain is the day's maximum probability. Music graphics represent playback state, not actual audio frequency data. First startup may briefly show Loading. The configurator previews approximate layout and sample data, not a pixel-exact emulation.

## Hardware validation

Flash the updated sketch, start either bridge, and try a full weather page, music plus weather, and CPU/RAM side by side. Check navigation, readable text, battery visibility, progress, weather loading, reconnection, and the unchanged full-screen GIF. Custom layouts add no BLE packets per frame. Physical hardware validation is still required.
