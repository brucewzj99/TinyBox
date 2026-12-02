# Security policy

Please avoid publishing vulnerability details in a public issue. Use [GitHub's private vulnerability reporting](https://github.com/brucewzj99/TinyBox/security/advisories/new) when it is available for this repository. Include the affected commit or version, platform, reproduction steps, and potential impact. Do not attach credentials, personal messages, or private session transcripts.

TinyBox is a development preview. Security fixes target the current development branch and future releases.

The ST BLE UART connection does not authenticate or encrypt TinyBox traffic at the application level. Nearby devices can connect when the display is available, so use it in a trusted environment. The Android backend binds to loopback and uses a local bridge key. Keep that key and Spotify's token cache private.
