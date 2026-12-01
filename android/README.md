# Build TinyBox Android

Requires Java 17, Gradle 8.9, Android SDK 35. Open this directory in Android Studio or run gradle :app:assembleDebug from here with the SDK configured. The debug APK is under app/build/outputs/apk/debug/app-debug.apk.

No Gradle wrapper binary is bundled; CI installs Gradle 8.9 explicitly. The app uses the Android framework only, with no third-party dependencies. It requires a Bluetooth MAC address and a local API key. It does not hold Spotify tokens. See ../docs/android.md for deployment.

The GitHub Actions artifact is a debug APK, not a production-signed release. Reinstallation from a different debug signing key may require uninstalling the existing app first (which removes its configuration).
