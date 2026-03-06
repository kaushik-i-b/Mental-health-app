# Android App (Jetpack Compose)

This Android app connects to the on-prem FastAPI backend in this repository.

## Features implemented

- Guardian registration (`/v1/auth/register-guardian`)
- Child profile creation (`/v1/auth/create-child-profile`)
- Chat session creation (`/v1/chat/sessions`)
- SSE chat messaging (`/v1/chat/messages`)
- Voice transcript stub call (`/v1/voice/transcribe`)
- Voice synthesis trigger (`/v1/voice/synthesize`)

## Open in Android Studio

1. Open Android Studio.
2. Select **Open** and choose `android-app`.
3. Wait for Gradle sync.
4. Run on emulator/device.

## Backend URL

The app uses `http://10.0.2.2:8000/` (Android emulator loopback to host) via `BuildConfig.BASE_URL`.

If running on physical device, update `buildConfigField` in `app/build.gradle.kts`.
