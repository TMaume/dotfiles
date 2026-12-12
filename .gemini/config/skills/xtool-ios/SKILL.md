---
name: xtool-ios
description: Build, sign, and deploy Swift/SwiftUI iOS apps on Linux (without Xcode) using xtool. Use when working with xtool, `xtool dev build`, `xtool devices`, `xtool install`, or cross-compiling iOS SwiftPM packages on Linux.
---

# Building & deploying iOS apps on Linux with `xtool`

Plain `swift build` / `swift test` on Linux cannot compile SwiftUI or UIKit targets (no Darwin/iOS SDK). `xtool` supplies the extracted iOS SDK and handles cross-compilation, code signing, and USB/network deployment to physical iOS devices.

## Key Commands

- **Build**: `xtool dev build` (in a SwiftPM-based xtool project root) outputs `xtool/<AppName>.app`.
  - Use `--configuration release` / `--ipa` / `--triple` as needed.
  - Note: `xtool` buffers stdout when not attached to a TTY, so logs may stay empty until compilation finishes.
- **List devices**: `xtool devices` (shows `Name [usb|network]: UDID`).
- **Install on device**: `xtool install --usb xtool/<AppName>.app` (accepts `.app` or `.ipa`).
- **Setup / SDK**: `xtool setup` (configures Apple Developer authentication and extracts the iOS SDK from an Xcode `.xip`).

## Known Limitations

- **No Simulator on Linux**: compilation + installing on a physical device is the only verification path.
- **Xcode `.xcodeproj` vs SwiftPM**: `xtool dev build` builds SwiftPM `Package.swift` / `xtool.yml` projects, not raw `.xcodeproj` files directly without adapting them.
- **App Extensions / Widgets**: `xtool dev build` emits a single `.app` executable (no `.appex` / `PlugIns/`), so WidgetKit/App Extensions are not supported via `xtool dev build`.
- **Launching**: `xtool launch <bundleID>` may fail with `"Could not find an installed app"` when the on-device bundle ID is team-prefixed; launch the app manually on the device.
