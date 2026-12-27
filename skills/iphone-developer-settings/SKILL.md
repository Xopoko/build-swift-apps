---
name: iphone-developer-settings
description: Use during physical iPhone app and game testing, UI automation, profiling and bug reproduction. Identify settings that can affect FPS, GPU overlays, hangs, network conditions, background restoration, Universal Links, widgets and sandbox purchases. Inspect Settings / Developer with XCUITest or change a value on explicit request.
---

# iPhone Developer settings

For an explanation, use the [catalog of 52 rows](references/catalog.md)
and [submenus and side effects](references/panels.md). For current values
read the requested phone. The reference comes from an iPhone Air on
iOS 27.2.1 in English. Identifiers, availability and labels can change.

## Match the test to the control

During a normal device test, use this guide to identify relevant variables
from the request, logs and previous observations. Continue the primary
test without opening Settings. If evidence points to an override, explain
what it could change and which observation would confirm it. Mark unobserved
values as unknown. Do not list unrelated settings in the report.

| Task or symptom on a real iPhone | Relevant check |
| --- | --- |
| Game playtest, FPS, GPU time, frame pacing or thermal comparison | Metal HUD display and logging are independent. Compare runs with matching instrumentation. The Thermal State switch controls the visibility of the reading. |
| UI tests cannot take control, but unit tests work | Distinguish Enable UI Automation from Developer Mode and lock state. The signed reader also depends on UI automation. |
| Hangs or stalls | Hang Detection and Performance Trace can affect the capture plan. Confirm the need for a device restart before changing tracing. |
| Apps relaunch after backgrounding | Consider Fast App Termination. Compare process identity and restored state before diagnosing data loss. |
| Lag, packet loss or unexpected network cost | Distinguish the selected Network Link Conditioner profile from Enable. Check Network Override separately. |
| A link opens in the browser or a clip fails to appear | Match the URL to Universal Links or App Clips Diagnostics. Both rows say Diagnostics. |
| Unexpected widget refreshes, test purchases or score banners | Check WidgetKit Developer Mode, Sandbox Apple Account or Game Center testing for the relevant feature. Keep account data private. |

For a requested inspection, choose only the relevant paths from the
[catalog](references/catalog.md). The root reader does not extract account
details, and the presence of a row alone cannot confirm sign-in.

## Read the pane

Only occupy a phone when the user requests device interaction. A UI run
takes foreground control of Settings and installs a temporary signed
XCUITest runner. Check that the owner and other tests are idle.
For an ordinary physical device probe use
[iOS Device Debugger](../ios-device-debugger/SKILL.md).

Run the needed command from the plugin root, or replace
`python3 shared/apple.py developer-settings` with
`python3 "$SKILL_DIR/scripts/read_settings.py"` from elsewhere.

```sh
python3 shared/apple.py developer-settings --device "iPhone Air" --check
python3 shared/apple.py developer-settings --device "iPhone Air"
python3 shared/apple.py developer-settings --device "iPhone Air" --page METAL_HUD_CONFIG --page NLC
```

- `--check` checks the physical model, pairing, local network transport,
  Developer Mode, lock state and active test runners. A timeout is
  inconclusive. Use a unique local device ID if the model is ambiguous.
  Leave unlocking, trust and passcode entry to the owner. Never substitute
  a simulator. Confirming Developer Mode does not verify UI Automation.
- The other commands require Xcode, XcodeGen, a local development signing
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

## Inspect another panel or change a value

For custom XCUITest work copy the skill into a temporary `skills/` folder
alongside [the device probe](../ios-device-debugger/scripts/device_status.py)
at its original relative path. Adapt [the test](scripts/Inspect.swift) and
[launcher](scripts/read_settings.py) there. Keep the installed reader read-only.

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
3. For an explicitly requested change record the original state. Check
   the profile and Enable separately for network simulation. Arrange
   local recovery before an action that can cut Wi-Fi or UI Automation.
   Never disable the control channel in a test that depends on it.
   Traffic tests, resets, postbacks, account actions, firmware enrollment
   and device management each require a matching request.
4. Skip a change if the requested state already holds. Otherwise confirm
   the exact control, value and hittability, interact once and read again.
   Reopen the panel to verify persistence. Check the effect separately
   if requested. Metal HUD needs an app restart, Performance Trace a
   device restart. Do not initiate either solely to inspect a setting.
5. For temporary experiments restore only your own changes in reverse
   order, including on failure. Preserve concurrent edits. Report the
   device model, OS, observed values, changes, restoration and gaps.

Keep raw trees, screenshots and result bundles in disposable storage.
Exclude device IDs, accessory names, account addresses, phone numbers,
profile data and private URLs from reports.
