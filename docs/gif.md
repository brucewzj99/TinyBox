# GIF animation screen

Based on the RGB332 conversion and local playback approach in [GIF_for_TinyScreen](https://github.com/brucewzj99/GIF_for_TinyScreen).

For the USB sketch, run `python firmware/prepare_usb.py` after converting or removing a custom GIF, then reflash `firmware/TinyBoxUSB/TinyBoxUSB.ino`.

## Enable the screen

Flash the current TinyBox firmware first. A small built-in pixel animation is available without any extra assets. Add `gif` anywhere in the `screens` list in `backend/config.json`, for example:

```json
{
  "screens": ["clock", "gif", "host", "spotify"],
  "auto_rotate": true,
  "rotation_seconds": 15
}
```

This is an example of the relevant settings; preserve the rest of your configuration. Restart the PC bridge or Android Python backend. To loop the animation indefinitely while connected, select only `gif` or set `auto_rotate` to false and navigate to the page. The buttons still change pages. Bottom-left refreshes the host frame rather than restarting playback.

## Use your own GIF

1. Choose a short looping GIF you have permission to use. High contrast artwork works best at 96 × 64.
2. In the repository root, install the optional converter dependencies:

       python -m pip install -r firmware/requirements-gif.txt

3. Convert the GIF:

       python firmware/convert_gif.py "path/to/animation.gif"

   This creates `firmware/TinyBox/GifFrames.h`. The converter uses the original project's RGBA LANCZOS resize, integer centre crop, then RGB conversion (without black compositing) and original RGB332 rounding. It samples at most 16 frames, retaining GIF frame delays and combining skipped delays. You can choose a smaller limit with `--max-frames 8`.
4. Follow the [firmware upload instructions](../README.md#quick-start-flash-the-display) to compile and upload the sketch. If the build exceeds flash capacity, reduce the number of frames.
5. Restart the bridge and navigate to `gif`.

The header is ignored by Git to avoid accidentally publishing personal images. Delete it and reflash to restore the built-in demo. Changing the custom GIF requires reflashing: this is not live GIF uploading from the Android app or desktop.

## Limits

Each full-color frame occupies 6,144 bytes of flash (at most 98,304 bytes for 16 frames). The firmware advances one frame at a time without blocking delays, preserves button handling, and sends acknowledgments using the existing BLE protocol. GIF delays are bounded to 10–10,000 ms (100 ms fallback when missing or zero) and sampling may reduce smoothness. The host must stay connected; disconnecting or losing host updates returns the display to its waiting state. The GIF is full-screen, so the normal battery and header overlays are hidden. GIF brightness is 10, matching the original project; other pages return to brightness 5. Set `screen_rotation_seconds.gif` to control how long the GIF stays visible independently of the frame delays.

## Hardware smoke test

Enable the GIF alongside the clock. Check that it loops, that buttons switch pages, that automatic rotation still works, and that reconnecting or stopping the host returns the display to the appropriate state. Try a custom converted GIF and check for color, orientation and timing issues. Hardware validation is still required.
