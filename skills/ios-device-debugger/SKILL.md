---
name: ios-device-debugger
description: Install, launch and verify Swift apps on a physical iPhone or iPad with devicectl or Xcode MCP. Diagnose Device Interaction eligibility, device selection, signing, installed version, process, logs, app files and crash reports.
---

# iOS Device Debugger

Use a device the owner has already paired, unlocked and put in Developer
Mode. Never pair, unpair, trust, rename, reboot or change permissions.
Ask the owner for those steps through
[Device Hub](https://developer.apple.com/documentation/xcode/managing-your-simulated-and-physical-devices-in-device-hub).
Checking Developer Mode status needs no build, install or launch.
For live app verification, playtests and bug reproduction on an iPhone,
consult [iPhone Developer Settings](../iphone-developer-settings/SKILL.md)
before each test. Run `--recover` on the selected phone or use the guide's
`--temporary` wrapper for the minimum relevant controls. Leave all other
settings unchanged.
For Simulator work
use [the Simulator debugger](../ios-simulator-debugger/SKILL.md).

## Select the device

```bash
python3 "$SKILL_DIR/scripts/device_status.py" --device "$DEVICE" \
  --bundle-id "$BUNDLE_ID" --version "$VERSION" --build "$BUILD"
```

`SKILL_DIR` is this skill folder. The helper only lists devices, lock
state, apps and processes within one `--timeout`. It reads JSON
from `devicectl --json-output` and prints a short JSON summary. Exit 0
is ready, 1 needs the listed action or is inconclusive and 3 means a query failed. Without
`--device` it accepts only one physical iOS device. Several give
`device_ambiguous`. A query can open a connection to a paired device.
The helper first compares the `xcrun devicectl` wrapper with the installed
CoreDevice version. On a mismatch it stops with `coredevice_setup` instead
of letting the wrapper run `xcodebuild -runFirstLaunch`. Run that only with
approval. Unknown pairing, connection, Developer Mode or device type is
`inconclusive`, not ready. A timeout or locked screen is not proof of absence.

In a [matched workspace](../../shared/xcode-mcp.md#workspace) choose the
physical device from `XcodeListRunDestinations` by exact title and keep
the user's selection otherwise.

## Sign, install and launch

Build for `-destination "platform=iOS,id=$UDID"` with the project's team.
Pass `-allowProvisioningUpdates` only with approval. It can register
the device and create profiles. Resolve `APP` from `TARGET_BUILD_DIR` and
`FULL_PRODUCT_NAME`, then [verify the product](../../shared/verify-product.md)
before installing. Install only a requested fresh build.

- With MCP, `RunProject` builds, installs and launches. Use its
  [launch session](../../shared/xcode-runtime.md#launch-and-debugger)
  for console output and LLDB. Skip a second CLI install.
- Without MCP, run `xcrun devicectl device install app --device "$UDID" "$APP"`,
  then `xcrun devicectl device process launch --device "$UDID" "$BUNDLE_ID"`.
  Add `--terminate-existing` or `--console` only when requested.
  `--console` blocks until the app exits. Use a JSON file, not stdout.

Rerun the helper with `--running` and the expected version and build.
For a locked device ask the owner to unlock it. Never retry a launch in a loop.

## Physical device input

Treat run destinations and Device Interaction as separate lists.
On Xcode 27.2 (27B52) we observed only simulators in Device Interaction
with a connected, eligible iPhone selected for the scheme. Use the
hardware paths below unless the connected bridge explicitly lists the
intended phone or tablet for interaction. A schema mentioning hardware
or an eligible `XcodeListRunDestinations` entry alone is insufficient.

- If `Cannot select specified device` lists only simulators, keep the
  selected hardware. Do not retry by name, ID, or session type,
  switch to Simulator, or change pairing or permissions. For diagnosis
  alone, report the two lists and stop.
- For installation, launch or logs, use the [launch workflow](#sign-install-and-launch)
  or `devicectl` inspection as appropriate. For taps or UI assertions, use
  the project's authorized [UI test](../../shared/test-plans.md#xcode-mcp)
  on the same hardware or its usual device runner. Verify the case result.
  If neither can exercise the requested flow, report the unverified step.

When Device Interaction lists the requested hardware and input is in
scope, follow the host's Apple `device-interaction` skill and live schemas.
Use one authorized executor with start, synthesize and end capabilities.
Choose `DeviceInteractionStartSession` for the installed app or
`DeviceInteractionStartWorkspaceSession` for a new build. Pass the exact
device identifier. Before input or installation verify that
`deviceIsSimulator` is false and `deviceUUID` matches the selected hardware.
For a new build use `DeviceInteractionInstallAndRun` once in place of
the other launch paths. Confirm the intended app is foreground before
acting. Follow the [live schema checks](../../shared/xcode-runtime.md#verify-with-the-live-schema)
for hierarchy, verification and key names. Always end an owned session,
including on mismatch. Keep captures private.

## Logs, files and crashes

- Prefer `GetConsoleOutput` with a pattern and OSLog metadata. Empty
  output is inconclusive. For a bounded system log archive use
  `log collect --device-udid "$UDID" --last 5m --output "$PRIVATE_DIR/app.logarchive"`.
  It may need administrator rights. Filter with `log show --archive` by
  subsystem. Never use `--device`, which picks the first device.
- List app data only for development-signed builds:
  `devicectl device info files --device "$UDID" --domain-type appDataContainer --domain-identifier "$BUNDLE_ID" --subdirectory Documents`.
  Copy one named item with `device copy from` into a private temporary
  folder. Never use `copy to` or remove content without explicit approval.
- For crashes list `--domain-type systemCrashLogs` and copy only reports for
  the app and time window. Match binary UUIDs to the build's dSYMs.
- To debug a running app, find its PID with the helper, then attach
  with `xcrun lldb`, `device select "$UDID"`, `device process attach -p "$PID"`.
  Detach when done. For CPU samples use [Instruments](../../shared/cpu-profiling.md).
- `devicectl device sysdiagnose` and `devicectl diagnose` collect large,
  private archives. Use them only on request with an explicit destination.
  Pass `--no-finder` to `diagnose`.

Keep identifiers, logs, archives and copied files out of Git and reports.
Report device model and OS, build, install and launch results, version,
process, the relevant redacted evidence and remaining gaps.
