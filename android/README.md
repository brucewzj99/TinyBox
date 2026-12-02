# Build TinyBox Android

Requires Java 17, Gradle 8.9, Android SDK 35. Open this directory in Android Studio or run gradle :app:assembleDebug from here with the SDK configured. The debug APK is under app/build/outputs/apk/debug/app-debug.apk.

CI installs Gradle 8.9 explicitly. The app uses the Android framework only. Select the matching TinyBox ID by scanning in the app and enter the key from the local Python backend. The bridge stores its selection for reconnects. See [Android deployment](../docs/android.md).

The GitHub Actions artifact is a debug APK, not a production-signed release. Reinstallation from a different debug signing key may require uninstalling the existing app first (which removes its configuration).
