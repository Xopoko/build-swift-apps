---
name: ios-simulator-debugger
description: Build, launch, test or debug iOS Simulator apps, inspect UI trees, capture screenshots and read logs.
---

# iOS Simulator Debugger

Start from the selected device and preserve its state. For repeatable input
use [UI tests](../xcode-ui-test-stabilizer/SKILL.md). Prefer
[Instruments](../../shared/cpu-profiling.md) for profiling. Keep an existing
remote tool session on its own host.

## Build and launch

For an [Xcode MCP workspace](../../shared/xcode-mcp.md#workspace), check
the selected simulator. Choose one path.

- Use `BuildProject` for a build without launch. For logs or LLDB use
  [`RunProject` and the launch reference](../../shared/xcode-runtime.md#launch-and-debugger).
- For taps, scrolling or inspecting a screen follow the [device session](../../shared/xcode-runtime.md#device-input)
  lifecycle. Use the installed-app path for inspection. Check the expected
  screen is ready before interpreting a blank frame as a rendering bug.
- For a single capture use `simctl io` on the booted UDID. For custom
  flags, a specific installed build or unavailable MCP tools use the
  commands below. Device Hub and Simulator can provide direct input.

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

## Existing remote integration

If the host already uses [MobileBuildMCP](references/mobilebuildmcp.md),
use its session tools and device on that host. Keep Apple workspace
identifiers and remote session defaults separate.

Report the scheme, device/runtime, observed state, and any unverified step.
Quote only relevant redacted log lines.
