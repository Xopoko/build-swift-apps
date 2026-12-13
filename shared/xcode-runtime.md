# Xcode runtime checks

For workspace actions match the [scheme and destination](xcode-mcp.md#workspace).
Use the smallest action that proves the requested behavior. Keep the
existing session for inspection. Starting a new run may replace it.

## Preview

Find the file via `XcodeGlob` or `XcodeGrep`. Give `RenderPreview` its
navigator `sourceFilePath`. For multiple previews choose the intended
`previewDefinitionIndexInFile`. Use supported overrides for a locale,
variant or canvas control. Check `errors` and `renderedDestination`.
Inspect the image at `snapshot.path` on the rendering host. A path alone
cannot establish layout. For state changes, launch or persistence,
[exercise the running app](swiftui/verification.md).

## Launch and debugger

- For a normal scheme run use `RunProject`. This builds and launches.
  Avoid a redundant build or second launch. Check `runResult`, build
  errors, process and `launchSessionReference`. For device input with a
  fresh install use the device workflow below instead.
- Give `GetConsoleOutput` the launch reference, a short tail or pattern
  and, when needed, OSLog metadata. Verify the process and time window.
  Empty output is inconclusive. Use a scoped unified log query for
  missing events. Redact sensitive values.
- `InvokeDebuggerCommand` shares the existing LLDB session. Match the PID.
  For a new debug run set `attachDebugger` to true on `RunProject`. Check
  `process status` before commands requiring a pause. At a stop, inspect
  `bt` and relevant frame variables. Preserve user breakpoints and stops.
  Expression evaluation can run app code.
- Use `StopProject` only for a run you own when finished. Leave the app
  running when requested. Recheck the process before stopping.

## Device input

For interactive Simulator checks use Apple's `device-interaction` skill
with Xcode MCP. It is [installed separately](../docs/INSTALL.md#apple-device-interaction).
Use `simctl io` for a single frame of an already booted Simulator and
[XCUITest](../skills/xcode-ui-test-stabilizer/SKILL.md) for repeatable
regressions. A preview, unit test or build alone needs no device session.

### Assign one owner

Check the live tools and skill availability first. Apple's skill calls for
one subagent with exclusive use of the interaction session. Give it the
exact Simulator UDID, bundle ID, expected initial state, allowed actions
and observable result. Include the workspace identifier only when a new
build is needed. Let that agent start and end its own session. For an
existing session, use only an explicit private handoff from its owner.
Never log the key, share control, or delegate again inside the worker.

If the skill, required tools or delegation are unavailable, use a focused
UI test or report what remains unverified. Do not start a parallel driver,
install dependencies automatically or bypass denied access.

### Choose the session

- **Already installed.** Call `DeviceInteractionStartSession` with
  `deviceIdentifier` set to the exact UDID. No project access is needed.
  Keep the foreground app and its data intact for inspection. Skip build,
  reinstall and relaunch. Check that the selected device is already booted
  if the task requires preserving its state.
- **New build.** Match the [workspace](xcode-mcp.md#workspace), scheme
  and selected Simulator. Pass `workspaceIdentifier` and the UDID as
  `deviceIdentifier` to `DeviceInteractionStartWorkspaceSession`.
  Use `DeviceInteractionInstallAndRun` after validation below. It builds,
  installs and launches. Skip a separate `RunProject`. Preserve the scheme's
  arguments and environment unless the test needs one-run overrides.

For either start supply a unique human-readable `sessionIdentifier`. Record
the returned `interactionSessionKey` privately and arrange cleanup immediately.
Before installing or interacting, require `deviceIsSimulator` and the intended
`deviceUUID`. Device matching can be approximate. Check `skillToTrigger` and
the session requirements. Stop on mismatch. Use `interactionSessionKey`
for install and end, and `interactSessionKey` for synthesis.

### Observe and verify

1. Follow the live MCP schema. In Xcode 27.2 the skill's
   `DeviceEventSynthesize` corresponds to `DeviceInteractionSynthesize`.
   Start with an empty `interactionCommand`. Inspect the screenshot and
   hierarchy at `screenshotPath` and `hierarchyPath`. Confirm the app
   bundle, initial state and PID. Recapture a transient launch frame.
2. Derive each input from the latest hierarchy's `hitPoint`. Check the
   actual nested control and any `activationBundleId` before acting.
   Confirm the hit point is visible in the screenshot. The keyboard or
   an overlay can cover a row that still appears in the hierarchy.
   Use the Apple skill's tap, keyboard or swipe syntax. Never send
   secrets or guess coordinates from pixels. Recheck focus before typing.
3. After each action verify the changed value, visible rows or navigation
   in both captures. A successful tool call alone proves no UI change.
   Reacquire the hierarchy before a single retry, and only repeat safe
   actions. For an installed app `applicationState` may say `NotRun` even
   while it responds. Cross-check the PID, hierarchy and fresh screen
   before diagnosing an exit. Report unresolved discrepancies.
4. Save only requested evidence outside Git before cleanup. In a finally
   step call `DeviceInteractionEndSession` for the owned session, even on
   mismatch, timeout or failure. Confirm closure. Report the observed
   before/after state and any visual defects without private logs.
