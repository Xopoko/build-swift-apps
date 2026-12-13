---
name: ios-simulator-debugger
description: Build, launch, test or debug iOS Simulator apps, inspect UI trees, capture screenshots and read logs.
---

# iOS Simulator Debugger

Use the selected Xcode, `xcodebuild`, `simctl` and LLDB. For live interaction
use Device Hub or Simulator on the Mac. Use [UI tests](../xcode-ui-test-stabilizer/SKILL.md)
for repeatable input. Prefer [Instruments](../../shared/cpu-profiling.md) for profiling.
For an already configured remote tool session, stay on its host.

## Build and launch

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

## Optional remote or UI automation session

Use the active tool schemas. The examples below apply to configured
MobileBuildMCP sessions. Xcode's own bridge has different tools.

- Check `session_show_defaults` before building. Use `list_sims` and prefer
  the requested UDID or a compatible booted simulator. For a requested run,
  boot a matching available device as needed. Keep inspection-only work
  scoped to the existing session. Preserve app data and other simulators.
- Resolve the project or workspace and scheme with `discover_projs` and
  `list_schemes` if needed. Set `session_set_defaults` with that container,
  scheme, configuration and `simulatorId`. Avoid persisting temporary choices.
- Choose `build_sim`, `build_run_sim` or `test_sim` for the requested outcome.
  To relaunch an installed app use `launch_app_sim`. Resolve an unknown bundle
  ID from the selected build via `get_sim_app_path` and `get_app_bundle_id`.
  Stop on a failed build or launch and inspect the first relevant diagnostic.
- Use `snapshot_ui` to locate controls and `screenshot` to inspect rendering.
  Tap by identifier or label, focus before `type_text`, and use `gesture` for
  scrolling. Recheck the target before using coordinates. Wait for the
  expected change with `wait_for_ui` when available or refresh the snapshot
  within a bounded wait. [Match the evidence to the claim](../../shared/swiftui/verification.md).
- Read the returned runtime log path if present. For a reproducible crash,
  attach to the chosen app with `debug_attach_sim`, inspect `debug_stack`
  while paused, then resume and detach when done. If Swift expression
  evaluation fails, [check module paths](../../shared/swift-toolchain.md#debugging-a-copied-build).

Report the scheme, device/runtime, observed state, and any unverified step.
Quote only relevant redacted log lines.
