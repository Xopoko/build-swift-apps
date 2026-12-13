---
name: ios-rocketsim-operator
description: Inspect and control a running iOS Simulator with the RocketSim CLI, including stale snapshots or accessibility failures.
---

# RocketSim

For a generic simulator request, start with [native device tools](../../shared/xcode-runtime.md#device-input).
Use this workflow for RocketSim-specific actions or troubleshooting.

Use [Simulator debugging](../ios-simulator-debugger/SKILL.md) for builds,
installation and launch. For an inspection request, keep the current app
and Simulator state. Use the requested UDID.

1. Locate `rocketsim` on PATH. If needed, use the executable under
   `Contents/Helpers/rocketsim` in the active RocketSim app. Check
   `--help` for the installed syntax. The optional agent skill may be
   installed separately.
2. With RocketSim running, start with `rocketsim screen --udid "$UDID"`.
   Match the visible app and target before acting. Use a fresh screen and
   element IDs after navigation. When supported, pass the screen hash to
   reject interactions against stale content.
3. For an unavailable app connection, unknown device or permission failure,
   use `rocketsim doctor` and check `xcrun simctl list devices booted`.
   If the runtime reports `accessibility_unavailable`, stop selector retries.
   Use an unannotated screenshot and verify a target visually before any
   coordinate action. Report when accessible labels cannot be checked.
4. Verify the postcondition on the same UDID with a new screen or screenshot.
   Keep captures private and note any steps that could not be exercised.

See the [RocketSim CLI guide](https://www.rocketsim.app/docs/features/agentic-development/rocketsim-cli/)
for installation, interaction commands and runtime limitations.
