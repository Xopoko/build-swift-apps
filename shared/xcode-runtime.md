# Xcode runtime checks

Match the [workspace, scheme and destination](xcode-mcp.md#workspace).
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

For one screenshot of a booted simulator, `xcrun simctl io "$UDID" screenshot "$PNG"`
is sufficient. For repeatable input use [UI tests](../skills/xcode-ui-test-stabilizer/SKILL.md).
For interactive MCP input check the session tools and the host's supported
Apple skills. Keep physical devices out of simulator work.

1. For an installed app use `DeviceInteractionStartSession` with the exact
   `deviceIdentifier`. Only for a build and install on the selected scheme
   use `DeviceInteractionStartWorkspaceSession` with the workspace handle.
   Give the session a unique descriptive `sessionIdentifier`. Both can
   boot a device. Preserve existing state for inspection-only requests.
2. On success arrange `DeviceInteractionEndSession` in cleanup, including
   failures. Keep `interactionSessionKey` private. Check `deviceUUID` and
   `deviceIsSimulator` against the intended device before any action.
   Matching can be approximate. Check `skillToTrigger` and session
   requirements. Some hosts require Apple's `device-interaction` skill
   and a delegated session. If the skill or delegation is unavailable or
   disallowed, end the session and use the native alternatives above.
3. In a supported workspace session use `DeviceInteractionInstallAndRun`
   for the fresh build, passing `interactionSessionKey`. For
   `DeviceInteractionSynthesize` the input is named `interactSessionKey`.
   Use the live schema. Capture the current state before sending input.
   Inspect `hierarchyPath` and `screenshotPath`. Derive positions from the
   latest hierarchy, then verify the resulting state after each action.
   Avoid unrequested activation, typing secrets or changing real data.
4. End only your session with `interactionSessionKey`. Confirm closure and
   report the state reached. Keep private captures and logs local.
