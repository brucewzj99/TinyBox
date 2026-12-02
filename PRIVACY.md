# Privacy and network connections

TinyBox runs its bridge locally. What it reads and sends depends on the screens and integrations you enable.

| Feature | Destination or local data | When used |
| --- | --- | --- |
| Spotify | Spotify authorization and Web API. The token cache is stored in `backend/.spotify-token-cache`. | When Spotify is configured and authorized. |
| Codex | Launches the local Codex CLI, which contacts its configured services to read account limits. | When the Codex screen is enabled and shown. |
| Weather | Open-Meteo receives the configured latitude and longitude. | When the weather screen is enabled and shown. The default coordinates are Singapore. |
| Agent activity | Reads local process names through psutil. | When the Agents or Claude screen is shown. Counts may include idle processes. |
| Status and Claude status | Reads local JSON files from `backend/`. | When the corresponding screen is shown. |
| Bluetooth | Sends display text and button commands over BLE. | While connected. BLE UART has no application-level authentication. |
| Setup and installation | The launchers use Python's package index. Firmware preparation downloads a vendor example from GitHub. | During dependency installation or firmware preparation. |

The display can be visible to others nearby. Keep private messages and credentials out of status feeds. The project ignores `.env`, token caches, bridge keys, and status files in Git.
