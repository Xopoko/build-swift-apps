---
name: ios-simulator-debugger
description: Build, run and debug iOS Simulator apps. Test permissions, push, location, media, Dynamic Type, Duo displays and video. Verify UI input with Apple device-interaction.
---

# iOS Simulator Debugger

Match the requested Simulator UDID, bundle and build on the Mac that owns
the session. Use [UI tests](../xcode-ui-test-stabilizer/SKILL.md) for repeatable
regressions and [Instruments](../../shared/cpu-profiling.md) for profiling.

For push, location, media, permissions, status bar, appearance, Dynamic
Type, display selection, recording or disposable devices, use
[Simulator environment checks](references/environment.md). For changing
window sizes and poses use the [adaptive matrix](../../shared/swiftui/adaptive.md).

## Build and launch

Choose one path for the requested outcome.

- **Touch or hierarchy.** Use Apple's [`device-interaction` workflow](../../shared/xcode-runtime.md#device-input).
  For an installed app delegate an installed-app session without opening
  a project. For a fresh build delegate a workspace session with the
  selected scheme and destination. Verify the effect of each input.
- **Build or debug.** For an [Xcode workspace](../../shared/xcode-mcp.md#workspace)
  use `BuildProject` for a build alone or [`RunProject`](../../shared/xcode-runtime.md#launch-and-debugger)
  for a launch with logs or LLDB. Keep an existing session for inspection.
- **Capture only.** Use `simctl io` on the booted UDID. For multiple displays select the intended screen explicitly. Verify that the
  intended screen is ready. A blank launch frame can be transient.
- **Custom launch or missing bridge.** Use the CLI below. On a remote
  Mac keep commands, device selection and captures on that host.

## Command line

Check for an existing session and preserve unrelated devices and app state.
For inspection alone, skip building, booting and installation.

Use `xcrun simctl list devices available` and select a specific UDID.
Build or test the chosen Xcode scheme with
`-destination "platform=iOS Simulator,id=$UDID"`.
For Xcode tests with a fixed destination and selector, [verify the new bundle](../../shared/test-plans.md).
For noisy builds use the [summary helper](../../shared/build-evidence.md).
Find the selected app's `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME` and
`PRODUCT_BUNDLE_IDENTIFIER` in matching `-showBuildSettings` output.

For a fresh build, set `APP` to that bundle and `BUNDLE_ID` to its identifier.
For launch-only work on an installed app, skip installation.

```bash
xcrun simctl bootstatus "$UDID" -b &&
  xcrun simctl install "$UDID" "$APP" &&
  xcrun simctl launch "$UDID" "$BUNDLE_ID"
```

For launch output, add `--console` to the launch above to stream stdout
and stderr from the start. For unified logging, start a filtered stream
before the action using the app's actual subsystem.

```bash
xcrun simctl spawn "$UDID" log stream --level info \
  --predicate 'subsystem == "com.example.app"'
```

If the app is already running, preserve its state unless relaunch is in scope.
Capture a frame with `xcrun simctl io "$UDID" screenshot "$PNG"` when useful.
For native interaction checks use the project's UI tests.

For crashes use Xcode's Attach to Process with the correct app and device,
capture the stack and detach. For LLDB expression failures check
[module paths](../../shared/swift-toolchain.md#debugging-a-copied-build).
[Verify the interaction](../../shared/swiftui/verification.md) on the current build.

Report the scheme, device/runtime, observed state, and any unverified step.
Quote only relevant redacted log lines.
