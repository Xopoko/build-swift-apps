# Simulator environment and evidence

Use an explicit UDID throughout. Read `xcrun simctl help SUBCOMMAND` on
the selected Mac. Record the runtime, device type and target bundle ID.
Inspect `simctl list devices available -j`, `appinfo` and the visible app
before changing anything. Multiple devices can be booted.

## Disposable state

Use a fresh device for first-run, destructive or non-restorable tests.
Pick compatible identifiers from `xcrun simctl list runtimes -j` and
`xcrun simctl list devicetypes`. A device can require a specialized runtime.

```bash
UDID="$(xcrun simctl create "$TEST_NAME" "$DEVICE_TYPE" "$RUNTIME")" || exit 1
xcrun simctl bootstatus "$UDID" -b
```

Keep the returned ID for [cleanup](#cleanup) even after failures. Check the terminal
message as well as the exit code. On data migration failure, retry booting
the disposable device once and check readiness again. Verify install and
launch independently. Report any remaining migration issue. After installation
confirm `xcrun simctl appinfo "$UDID" "$BUNDLE_ID"` and verify the UI.
When authorized to reproduce existing state, `xcrun simctl clone "$SOURCE_ID" "$TEST_NAME"`
copies private data. Use a known stopped source and the newly returned
UDID. Do not shut down a user's device to create a clone.

## Scoped visual checks

For one bounded check on an exclusively controlled booted device, run from
this skill. Replace the final command with a test that waits for the UI.

```bash
python3 scripts/with_ui.py --udid "$UDID" --appearance dark \
  --increase-contrast enabled --content-size accessibility-large \
  -- xcrun simctl ui "$UDID" content_size
```

The helper reads and verifies the settings, passes UDID to the command,
then restores changes in reverse order even on command failure. It cannot
recover from a hard kill or shutdown. Keep the original values and check
them again with `xcrun simctl ui "$UDID" appearance`, `increase_contrast`
and `content_size`. Verify the actual rendered app, including truncation,
focus, scrolling and touch targets. A setting read alone proves only that setting.

## Feature scenarios

Use synthetic payloads and private output paths. For settings without
reliable readback use the disposable destination.

| Scenario | Action and evidence |
| --- | --- |
| Protected resource | `xcrun simctl privacy "$UDID" reset photos "$BUNDLE_ID"` for a supported service. Check the runtime list first. Test the actual prompt and grant or denial. For seeded states substitute `grant` or `revoke`. Recheck PID since the app can terminate. |
| Push | `xcrun simctl push "$UDID" "$BUNDLE_ID" "$PAYLOAD"` using an aps JSON fixture. Exercise foreground, background and tap navigation. Delivery here cannot verify APNs credentials. |
| Location | `xcrun simctl location "$UDID" set 37.33,-122.03` or `start` with waypoints. Verify app updates and denial behavior. End the owned simulation with `clear`. |
| Media | `xcrun simctl addmedia "$UDID" "$FIXTURE"` and verify the app's picker and import. Avoid changing a personal library. |
| Deep link | `xcrun simctl openurl "$UDID" "$URL"` and verify destination and selection on cold and warm starts. |
| Status bar | Check `xcrun simctl status_bar "$UDID" list`. On a clean disposable device use `override --time 9:41` for captures and `clear` afterward. |

For a changed PID or stale hierarchy, stop sending input, reconcile installed
and foreground state, then reacquire fresh evidence. Avoid repeating a
purchase, submission or destructive action after a timeout.

## Display and video

Use `xcrun simctl io "$UDID" enumerate` to locate the active framebuffer
and its UUID. With ambiguous displays select the intended screen explicitly.
For a selector error use the names or IDs reported by simctl. Power alone can be ambiguous. A second powered display can return a black frame while the first shows the app.
Re-enumerate after [Duo transitions](../../../shared/swiftui/adaptive.md).
For a single default display omit `--display`. Before taking a screenshot,
[verify the scene and comparison state](../../../shared/swiftui/verification.md).
Inspect the saved frame's dimensions and visible content.

```bash
xcrun simctl io "$UDID" screenshot --display="$DISPLAY_ID" "$PNG"
xcrun simctl io "$UDID" recordVideo --display="$DISPLAY_ID" --codec=h264 "$MOV"
```

Wait for the first-frame confirmation before starting the action. Send
SIGINT only to the owned recorder, wait for it to exit, then check duration
and frames around the transition. A Simulator movie still needs editing
and validation against [App Preview requirements](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/)
before any authorized upload.

## Cleanup

Close owned sessions and restore changed settings. For a device created
or cloned by this test, look up its exact returned UDID in
`xcrun simctl list devices -j`. If a successful listing omits it, stop.
If booted, run `xcrun simctl shutdown "$UDID"`. Recheck state after
a transition or shutdown error. Once in `Shutdown`, including a device
already off, run `xcrun simctl delete "$UDID"` directly and verify absence.
Report unresolved failures. Never erase or delete other devices.
