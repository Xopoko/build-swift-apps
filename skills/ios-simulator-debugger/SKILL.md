---
name: ios-simulator-debugger
description: Build, run and debug iOS Simulator apps. Test permissions, push, location, media, Dynamic Type, Duo displays and video. Verify UI input with Apple device-interaction.
---

# iOS Simulator Debugger

Match the UDID, build and bundle ID on the Mac that owns the session.
Preserve existing state. Inspection alone needs no build, boot or relaunch.

Check readiness before diagnosing a launch. From this skill run
`python3 scripts/simulator_status.py --udid "$UDID" --bundle-id "$BUNDLE_ID"`.
Omit the bundle for [boot status only](scripts/simulator_status.py). For boot, service,
runner, parallel or Device Hub failures see [diagnosis](references/diagnosis.md).
Before claiming a fix, [verify the product](../../shared/verify-product.md).

## Build and launch

- For taps or hierarchy inspection use [Apple device input](../../shared/xcode-runtime.md#device-input).
  For repeatable regressions use [UI tests](../xcode-ui-test-stabilizer/SKILL.md).
- In a [matched workspace](../../shared/xcode-mcp.md#workspace) use
  `BuildProject` for builds or [`RunProject`](../../shared/xcode-runtime.md#launch-and-debugger)
  for logs and LLDB. Reuse an existing launch.
- For capture, permissions, push, location, temporary UI settings or Duo
  displays see [Simulator controls](references/environment.md). For
  [layout transitions](../../shared/swiftui/adaptive.md) verify retained state.
- For CPU sampling use [Instruments](../../shared/cpu-profiling.md).

## Command line

For custom launches or without MCP select a UDID from
`xcrun simctl list devices available`. Build the requested scheme with
`-destination "platform=iOS Simulator,id=$UDID"`. Resolve `APP` from
`TARGET_BUILD_DIR` and `FULL_PRODUCT_NAME` and `BUNDLE_ID` from
`PRODUCT_BUNDLE_IDENTIFIER` in matching build settings.
[Check the result bundle](../../shared/test-plans.md) for targeted tests.

Install only a requested fresh build.

```bash
xcrun simctl bootstatus "$UDID" -b &&
  xcrun simctl install "$UDID" "$APP" &&
  xcrun simctl launch "$UDID" "$BUNDLE_ID"
```

For an installed app launch only when requested. Use `--console` for
launch output or start `xcrun simctl spawn "$UDID" log stream --predicate 'subsystem == "com.example.app"'`
with the real subsystem before reproducing. For crashes attach Xcode
to the correct process, capture the stack and detach. Check
[module paths](../../shared/swift-toolchain.md#debugging-a-copied-build)
for LLDB import errors. Report device, build, observed behavior and gaps
with only relevant redacted logs.
