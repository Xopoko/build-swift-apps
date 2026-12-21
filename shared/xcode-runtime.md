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

For an actual iPhone or iPad follow the [physical device workflow](../skills/ios-device-debugger/SKILL.md).
The following instructions apply to Simulator sessions.

For live Simulator input use [Apple's `device-interaction`](../docs/INSTALL.md#apple-device-interaction)
with Xcode MCP. Give one authorized worker the UDID, bundle, initial state,
permitted actions and observable result. Use an existing session only by
private handoff. Keep scheme arguments and environment unless asked to override them.
No concurrent drivers. If the skill, delegation or tools
are unavailable, use [XCUITest](../skills/xcode-ui-test-stabilizer/SKILL.md)
within scope or report the gap. A still frame needs only `simctl io`.

### Choose the session

- **Installed app:** `DeviceInteractionStartSession` with the booted UDID.
  Preserve state. Skip project access, build, install and relaunch.
- **New build:** `DeviceInteractionStartWorkspaceSession` with the
  [matched workspace](xcode-mcp.md#workspace) and UDID. After validation,
  use `DeviceInteractionInstallAndRun` once. Skip a separate `RunProject`.

Pass the UDID as `deviceIdentifier` and a unique `sessionIdentifier`.
Keep the returned key private. Arrange `DeviceInteractionEndSession`
in cleanup for every owned session, including failures and mismatches.
Require `deviceIsSimulator` and the intended `deviceUUID` before proceeding.

### Verify with the live schema

In Xcode 27.2 Apple's `DeviceEventSynthesize` maps to
`DeviceInteractionSynthesize` with `interactSessionKey`. Install and end
use `interactionSessionKey`. Check the connected tools before use.

Start with an empty `interactionCommand`. Confirm bundle, foreground UI
and PID from fresh evidence. An installed app can respond despite `NotRun`.
Follow Apple's input syntax using a current, visible hierarchy hit point.
Keep inspections read-only. Verify each permitted change on screen and
in the hierarchy. Retry a safe action at most once after a fresh capture.
Never replay a sensitive action or type secrets. Confirm session closure and report the observed result.
