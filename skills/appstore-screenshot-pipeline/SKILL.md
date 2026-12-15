---
name: appstore-screenshot-pipeline
description: "Automate App Store screenshot capture in iOS Simulator with simctl, UI tests, optional framing and batch review."
---

# App Store Screenshot Pipeline

Capture on the Mac that owns the simulator. Keep capture separate from
publication. Follow [ASC operations](../../shared/asc/operations.md) for any
external change. Use `appstore-screenshot-studio` for marketing composition.

For deterministic status bars, Dynamic Type and multi-display captures
follow [Simulator environment checks](../ios-simulator-debugger/references/environment.md).
Keep a verified raw capture per screen for [versioned panels](../appstore-screenshot-studio/SKILL.md#versioned-sets).

## Capture

For interactive staging use Apple's [`device-interaction` workflow](../../shared/xcode-runtime.md#device-input).
Have the session owner verify each state and save the intended full-resolution
capture before cleanup. Check pixel dimensions. Use `simctl io` on the same
UDID if a session image is only preview size. Exclude thumbnails and private
hierarchies. Reuse an installed app when it matches the intended build.
For repeatable locale batches follow the steps below.

1. Inspect the project's capture setup and supported simulator destinations.
   Match the bundle ID, scheme, UDID, locale and target device family. Use
   deterministic sample data with no personal information. Choose an empty
   output directory for each locale.
2. For a known state use `simctl io`. For a sequence, use the project's
   XCUITests to reach each state and save screenshot attachments. Export
   them from the [result bundle](../../shared/build-evidence.md#result-bundles).
   Keep device-wide location and status bar changes on a disposable device.
3. Reuse an existing installation when it matches the intended build. For a
   fresh install, boot the selected simulator if needed, wait for readiness
   and resolve the app path from build settings.

   ```bash
   xcrun simctl bootstatus "$UDID" -b &&
   xcodebuild -project "App.xcodeproj" -scheme "App" -configuration Debug \
     -destination "platform=iOS Simulator,id=$UDID" -derivedDataPath ".build/DerivedData" build &&
   xcrun simctl install "$UDID" "$APP_PATH" &&
   xcrun simctl launch "$UDID" "$BUNDLE_ID" -AppleLanguages "(de)" -AppleLocale "de_DE"
   ```

4. Verify the actual language and state before each capture. Prefer process
   launch arguments or a project test configuration. A capture tool may
   relaunch the app, resetting those arguments. Use a disposable simulator
   for any device-wide locale change. Keep distinct UDIDs for parallel runs.
   Capture the verified state to a fresh PNG.

   ```bash
   xcrun simctl io "$UDID" screenshot "$OUTPUT"
   ```

## Existing asc plans

Only for a requested existing plan, check `asc screenshots run --help`,
the configured provider, side effects and any upload settings. Some
Simulator plans require AXe via the [explicit asc-capture profile](../../docs/INSTALL.md#store-screenshot-generation).
Use a disposable simulator for plans with location or status bar overrides.
Location can persist after the run, while status bar cleanup can clear
earlier overrides. Keep failure captures private because they can show
other apps. Do not run two drivers on the same device.
For a native migration reproduce the plan's states in
XCUITest or Apple device-interaction and compare the resulting captures.

## Optional framing and review

Check `asc screenshots frame --help`, `kou --version` and the installed
CLI's required [Koubou version and frames](https://github.com/rorkai/App-Store-Connect-CLI/blob/main/website/src/content/docs/commands/screenshots.mdx).
Select a matching device. Preserve raw files. Inspect the framing, text
clipping, orientation, dimensions and order for every output.

```bash
asc screenshots list-frame-devices --output json
asc screenshots frame --input "./screenshots/raw/home.png" --output-dir "./screenshots/framed" --device "FRAME_ID" --output json
asc screenshots review-generate --framed-dir "./screenshots/framed" --output-dir "./screenshots/review"
asc screenshots review-open --output-dir "./screenshots/review"
```

Use `appstore-screenshot-validator` on final assets. Record reviewed files,
device type, locale, failures and paths. Use `review-approve --all-ready`
only when every included asset is approved.

## Upload only if requested

Inspect `asc screenshots plan --app "APP_ID" --version "1.2.3" --review-output-dir "./screenshots/review" --output json`.
Verify the intended locale, append or replacement behavior, existing assets
and limits before running the authorized plan with `asc screenshots apply`
and `--confirm`. Re-list the target screenshot sets and report actual state.
