# Status page

The Status page shows the latest update from a script or service on the PC running TinyBox. It appears in the normal slideshow or when you navigate to it with the buttons. Each update stays eligible for two minutes, then the page returns to its idle view.

| Source | Example on the OLED |
| --- | --- |
| Telegram bot alert | `TELEGRAM` / `New alert` / `Hermes` / `Open Telegram` |
| Hermes task | `HERMES` / `Task done` / `Report ready` |
| GitHub build | `GITHUB` / `Build failed` / `TinyBox` |
| Local backup | `BACKUP` / `75% complete` / `Files syncing` |

## Try a Telegram-style alert

Run this Python example from the TinyBox repository folder, then switch to the Status page. The example writes a local sample.

```python
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

output = Path("backend/status.json")
status = {
    "header": "TELEGRAM",
    "title": "New alert",
    "subtitle": "Hermes",
    "detail": "Open Telegram",
    "updated_at": time.time(),
}
with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as file:
    temporary_path = Path(file.name)
    json.dump(status, file)
try:
    temporary_path.replace(output)
finally:
    temporary_path.unlink(missing_ok=True)
```

To connect a bot you operate, have its alert handler publish a brief summary to the same file on the TinyBox PC. A bot hosted elsewhere needs a relay on the PC. Mirroring personal Telegram Desktop notifications would require a separate desktop notification collector. For Telegram bot access rules, see the [Telegram bot FAQ](https://core.telegram.org/bots/faq#what-messages-will-my-bot-get).

TinyBox limits the header to nine ASCII characters and each body line to thirteen. `updated_at` is the current Unix timestamp in seconds. Use short summaries suitable for a shared display, and keep chat messages, sender names, and bot tokens out of the feed. [BLE protocol](protocol.md)
