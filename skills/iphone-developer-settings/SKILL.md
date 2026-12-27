---
name: iphone-developer-settings
description: Use during physical iPhone app and game testing, UI automation, profiling and bug reproduction. Identify settings that can affect FPS, GPU overlays, hangs, network conditions, background restoration, Universal Links, widgets and sandbox purchases. Inspect Settings / Developer with XCUITest, recover pending changes and apply temporary controls for requested tests.
---

# iPhone Developer settings

For an explanation, use the [catalog of 52 rows](references/catalog.md)
and [submenus and side effects](references/panels.md). For current values
read the requested phone. The reference comes from an iPhone Air on
iOS 27.2.1 in English. Identifiers, availability and labels can change.

## Before every physical iPhone test

Use only the selected iPhone. Replace "iPhone Air" with its unique selector.
For a requested test, choose the fewest relevant controls without asking
again. Respect limits on device access or changes. Use none for unrelated
tests. From the project's working directory, with PLUGIN_ROOT set to the
absolute package root, recover any pending changes before testing:

```sh
python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air" --recover
```

With no journal this requires no build or UI. Stop if recovery is blocked.
When the test needs temporary settings, use this wrapper instead. It runs
recovery first. For example, to observe the FPS graph:

```sh
python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air" \
  --temporary metal-hud --temporary fps-graph -- COMMAND ARG...
```

Replace `COMMAND ARG...` with the synchronous test command and preserve its
working directory and arguments. The child receives `BSA_DEVICE_UDID`.
Target that phone inside the child and wait for the full workload to finish.
Launch or relaunch the app inside the wrapper for HUD changes to take effect.

Repeat `--temporary NAME[=on|off]` as needed. The default is on.
Use `--temporary metal-log=off` only if the test needs logging off.

- Include `metal-hud` explicitly for HUD metrics. Select only the needed
  readings from `fps`, `fps-graph`, `gpu-time`, `frame-interval`,
  `frame-interval-graph`, `thermal-state`, `memory` and `refresh-rate`.
  Use `metal-log` independently for logging.
- Use `hang-detection`, `widgetkit` or `score-banners` only for corresponding
  diagnostics, widget tests or Game Center banner tests.
- Changes affect the whole phone. Reserve `fast-app-termination` for a
  specific state restoration test on a dedicated test phone.

UI work requires an unlocked, idle phone paired over Wi-Fi, UI Automation,
Settings at its root or Developer, and exact English controls. Stop on
mismatches or missing permissions. Leave network, restart-dependent,
account, security and reset controls untouched. Never reboot for a test.

Verify the applied values, test outcome and restoration separately. Report
the model, OS, relevant before and after values, restoration and gaps.
Coordinate with the project's scheduler so the phone stays dedicated
through cleanup. Avoid concurrent edits. The helper skips unchanged switches and
restores the others in reverse order. A surviving process attempts rollback
if its partner dies. After a host crash or lost access, keep the private journal in
`~/Library/Application Support/build-swift-apps/iphone-settings/`. Resume
on the same phone with `--recover` or the next `--temporary`. Report pending
recovery until verified.

## Match the test to the control

Use the request, logs and previous observations to choose controls.
Preserve baseline conditions when diagnosing existing overrides. Mark
unobserved values as unknown.

| Task or symptom on a real iPhone | Relevant check |
| --- | --- |
| Game playtest, FPS, GPU time, frame pacing or thermal comparison | Metal HUD display and logging are independent. Compare runs with matching instrumentation. The Thermal State switch controls the visibility of the reading. |
| UI tests cannot take control, but unit tests work | Distinguish Enable UI Automation from Developer Mode and lock state. The signed reader also depends on UI automation. |
| Hangs or stalls | Hang Detection and Performance Trace can affect the capture plan. Leave restart-dependent tracing unchanged. |
| Apps relaunch after backgrounding | Consider Fast App Termination. Compare process identity and restored state before diagnosing data loss. |
| Lag, packet loss or unexpected network cost | Distinguish the selected Network Link Conditioner profile from Enable. Check Network Override separately. |
| A link opens in the browser or a clip fails to appear | Match the URL to Universal Links or App Clips Diagnostics. Both rows say Diagnostics. |
| Unexpected widget refreshes, test purchases or score banners | Check WidgetKit Developer Mode, Sandbox Apple Account or Game Center testing for the relevant feature. Keep account data private. |

For a requested inspection, choose only the relevant paths from the
[catalog](references/catalog.md). The root reader does not extract account
details, and the presence of a row alone cannot confirm sign-in.

## Read the pane

Ordinary reads and `--check` are read-only and skip recovery. A UI run
takes foreground control of Settings and installs a temporary signed
XCUITest runner. Check that the owner and other tests are idle.
For an ordinary physical device probe use
[iOS Device Debugger](../ios-device-debugger/SKILL.md).

For requested inspection, run from the project:

```sh
python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air" --check
python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air"
python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air" --page METAL_HUD_CONFIG --page NLC
```

- `--check` checks the physical model, pairing, local network transport,
  Developer Mode, lock state and active test runners. A timeout is
  inconclusive. Use a unique local device ID if the model is ambiguous.
  Leave unlocking, trust and passcode entry to the owner. Never substitute
  a simulator. Confirming Developer Mode does not verify UI Automation.
- UI runs require Xcode, XcodeGen, a local development signing
  identity and one existing wildcard team covering the phone. Start in
  the Settings root or Developer. The helper uses a private temporary
  project, verifies the runner ID, reads all exposed root cells and
  removes only its own runner. It does not update provisioning.
- Repeat `--page` for selected panels from `--help`. These 12 paths report
  known switches, selected profiles and a subset of other values. The result
  `present` only confirms that a row exists. Verify `unknown`, `unmapped`, missing
  rows and disabled controls separately. Never infer Off from missing data.
- For `PREF_OPEN_ROOT`, navigate back only if safe to leave the current
  screen. For an unexpected dialog or a blocked panel stop and report
  what prevented inspection. If cleanup is inconclusive, reconnect to the
  same phone, query the exact temporary ID from the error with
  `devicectl device info apps`, remove only that runner and verify absence.

## Inspect another panel

For custom XCUITest work copy the skill into a temporary `skills/` folder
alongside [the device probe](../ios-device-debugger/scripts/device_status.py)
at its original relative path. Adapt [the test](scripts/Inspect.swift) and
[launcher](scripts/read_settings.py) there. Keep custom inspections read-only.

1. Activate `XCUIApplication(bundleIdentifier: "com.apple.Preferences")`.
   In Settings locate the **button** `com.apple.settings.developer`.
   Scroll clear of the floating search bar, check hittability, tap once
   and verify several cells such as `UIAGroup.0`, `NLC` and `METAL_HUD_CONFIG`.
2. Resolve a unique cell by ID in a fresh snapshot. Distinguish a
   navigation link from a switch or immediate action. The two Diagnostics
   links have different IDs. Verify the destination by its controls.
   SwiftUI can expose an internal navigation title. Read value, selection
   and enabled state separately. Scroll with overlap if the tree is
   incomplete. Check cropped or missing labels in a private screenshot.

Keep raw trees, screenshots and result bundles in disposable storage.
Exclude device IDs, accessory names, account addresses, phone numbers,
profile data and private URLs from reports.
