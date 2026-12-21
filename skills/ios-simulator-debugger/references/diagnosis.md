# Simulator diagnosis

Start from one explicit UDID, never `booted` or `all`. Run from this skill:

```bash
python3 scripts/simulator_status.py --udid "$UDID" --bundle-id "$BUNDLE_ID" --timeout 10
```

It prints one JSON line. Exit 0 is `ready`, 1 is a definite not-ready state
and 2 is unknown. It never boots, installs, opens a UI or writes files. Each
of at most four `xcrun` probes stops at `--timeout`. A booted device also
needs the visible app checked. A missing default-set device can be a test
clone or preview device. List clones with `xcrun simctl --set testing list devices`.

| Status | Meaning and next step |
| --- | --- |
| `shutdown`, `transition` | Not probed further. Boot only with permission. |
| `booting`, `migrating` | Still in progress at the bound. Check again. |
| `boot-failed` | Boot or data migration failed. See [boot migration](#boot-migration). |
| `app-missing` | Bundle not installed on this UDID. Install only a requested build. |
| `runtime-unavailable`, `device-missing` | Wrong Xcode, runtime or device set. Do not repair silently. |
| `ambiguous` | Duplicate UDID or runtime match. Ask which one to use. |
| `service-unavailable`, `access-denied` | See [CoreSimulator access](#coresimulator-access). |
| `setup-required` | The `simctl` wrapper would run `xcodebuild -runFirstLaunch`. Ask first. |
| `timeout`, `probe-failed`, `tool-unavailable` | Inconclusive. Report the detail. |

## Boot migration

`bootstatus` reports `Waiting on Data Migration`, then `Finished` or
`Data Migration Failed`. Without `-b` it only waits. Read
`xcrun simctl bootstatus "$UDID" -d` for plugin details. A failed boot
can leave an unusable `Booted` device. On a disposable device retry once
as in [disposable state](environment.md#disposable-state). On a user device
report the failure and stop. Do not erase it.

## CoreSimulator access

`CoreSimulatorService connection became invalid` from every command
usually means the agent sandbox blocked the service, not a broken device.
Check again from the user's approved unsandboxed shell on the Mac and user
session that own the device. Match `xcode-select -p` or `DEVELOPER_DIR`
with the build. Never kill the service, delete devices or switch Xcode
to clear an error.

## Runner or app

A UI test has two processes: the test runner, usually `TEST_BUNDLE_ID.xctrunner`,
and the app. Read the first failure in the
[result bundle](../../../shared/test-plans.md). Install, launch or
connection errors naming the runner are runner or host failures. An app
crash, assertion or missing element under a running runner is app or test
evidence. Check each bundle with the status helper. Find host crash reports
in `~/Library/Logs/DiagnosticReports` by process name and time. Do not
rerun until the result bundle is preserved.

## Hardware differences

The Simulator runs on the host CPU and GPU. Frame rate, GPU timing,
memory pressure, thermal state, camera, sensors and some Metal features
differ from a device. Virtual and remote hosts can also differ from a
local Mac. Compare runs only on the same host, Xcode and runtime. Query
features at runtime instead of assuming parity. Use a device for
performance and hardware claims.

## Destructive actions

These change or remove state: `boot`, `bootstatus -b`, `shutdown`,
`reboot`, `erase`, `delete`, `upgrade`, `uninstall`, `install_app_data`,
`keychain reset`, `privacy reset`, `runtime delete`, `runtime unmount`
and `delete unavailable`. Runtime removal shuts down booted devices.
Require explicit authorization and a disposable or exactly named UDID.
`simctl diagnose` collects all booted devices unless limited with
`--udid`. Run it only when requested, with `-b`, a private `--output`
and no `--data-containers`.

## Parallel workers

Give each worker an exclusive UDID, DerivedData and result bundle. Two
runs or input drivers on one device can corrupt each other's evidence.
xcodebuild parallel testing creates clones in the `testing` set. Limit
them with `-parallel-testing-worker-count` and
`-maximum-concurrent-test-simulator-destinations`. Leave clone cleanup
to xcodebuild unless the run created and abandoned them.

## Device Hub

Xcode 27 opens simulators in Device Hub, bundled in
`Xcode.app/Contents/Applications`. Use it for interactive viewing,
hardware keyboard input and Duo poses. Selecting a device can boot it.
Quitting can shut down the simulators it started. Use it on a shared
device only with permission, then recheck with the status helper.

Confirm behavior with [verify product](../../../shared/verify-product.md).
