# Helpers, agent apps and permissions

## Registered versus running

`SMAppService.status` reports registration and approval, not a process.

| Status | Meaning | Next check |
| --- | --- | --- |
| `.notRegistered` | Never registered or since unregistered | The app's registration call and its error |
| `.enabled` | Registered and eligible to run | A matching process or launchd job state |
| `.requiresApproval` | The user must allow it in Login Items, or revoked it | Ask the user. Do not toggle settings |
| `.notFound` | No such service in this bundle | Bundle layout and plist or helper identifier |

Read status from the app that owns the service. A login item helper lives in
`Contents/Library/LoginItems`. Agent and daemon plists live in
`Contents/Library/LaunchAgents` or `LaunchDaemons` and can name the
executable with `BundleProgram`. The app must be code signed. Daemons
also need notarization and admin approval. Registration errors include
`kSMErrorAlreadyRegistered`, `kSMErrorLaunchDeniedByUser` and
`kSMErrorInvalidSignature`.
After changing a helper plist or executable, the service must be
registered again. See [helper executables](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos).

To prove a helper runs, match a live PID to the executable inside the
expected app copy. For an agent, `launchctl print gui/$(id -u)/LABEL`
shows its state and last exit. Use `system/LABEL` for a daemon. That
output is not a stable format. Several installed copies can each register.
Avoid calling `register`, `unregister` or opening Login Items settings
unless asked. Unregistering stops a running helper.

## Agent apps

`LSUIElement` makes an accessory app with no Dock icon or app menu. It
activates through its windows or code. `LSBackgroundOnly` sets the prohibited
policy, which allows no windows. It is also the default for an executable
without an `Info.plist`. Check the
built value with `plutil -extract LSUIElement raw -o - "$app_bundle/Contents/Info.plist"`
and the runtime `NSApp.activationPolicy()`. For menu bar behavior see
[menu bar extras](../../macos-swiftui-architect/references/menu-bar-extra.md).

## Entitlements and privacy permissions

Read entitlements from the built product, not the source file:
`codesign -d --entitlements - --xml "$app_bundle"`. Check sandbox, Apple Events
(`com.apple.security.automation.apple-events` with Hardened Runtime) and the
matching usage description such as `NSAppleEventsUsageDescription`.
Compare `codesign -d -r- "$app_bundle"` across builds. Privacy decisions
follow code identity, and an ad hoc signature changes on every build.

Check state without prompting from the app itself: `AXIsProcessTrusted()`,
`CGPreflightScreenCaptureAccess()` and `AEDeterminePermissionToAutomateTarget`
with `askUserIfNeeded` false. Each answers for the calling process only.

For a denial, query a short window and filter by subsystem and bundle.
Use `/usr/bin/log`, since `log` is a zsh builtin.

```bash
/usr/bin/log show --last 5m --info --style compact \
  --predicate 'subsystem == "com.apple.TCC" AND composedMessage CONTAINS "com.example.App"'
```

Redact unrelated apps before quoting. Run `tccutil reset SERVICE BUNDLE_ID`
only when the user asks, and never without the bundle identifier.

## Visible windows

A running process can have no window, an offscreen window or one on
another Space. Separate these checks:

1. **Exists:** the app's `AXWindows` or `NSApp.windows`.
2. **Ordered on screen:** `CGWindowListCopyWindowInfo` with
   `kCGWindowListOptionOnScreenOnly`, matched by `kCGWindowOwnerPID`.
   Window titles can be absent without Screen Recording access.
3. **Visible:** not `AXMinimized`, a frame on an attached display, and
   `occlusionState` containing `.visible`. Transparent or non-rectangular
   windows can report visible while hidden.

Accessibility queries need a trusted inspecting process. Report which
check passed and leave permission changes to the user.
