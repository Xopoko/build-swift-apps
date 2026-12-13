# Existing MobileBuildMCP sessions

Use the active tool schemas. The examples below apply to configured
MobileBuildMCP sessions. Xcode's own bridge has different tools.

- Check `session_show_defaults` before building. Use `list_sims` and prefer
  the requested UDID or a compatible booted simulator. For a requested run,
  boot a matching available device as needed. Keep inspection-only work
  scoped to the existing session. Preserve app data and other simulators.
- Resolve the project or workspace and scheme with `discover_projs` and
  `list_schemes` if needed. Set `session_set_defaults` with that container,
  scheme, configuration and `simulatorId`. Avoid persisting temporary choices.
- Choose `build_sim`, `build_run_sim` or `test_sim` for the requested outcome.
  To relaunch an installed app use `launch_app_sim`. Resolve an unknown bundle
  ID from the selected build via `get_sim_app_path` and `get_app_bundle_id`.
  Stop on a failed build or launch and inspect the first relevant diagnostic.
- Use `snapshot_ui` to locate controls and `screenshot` to inspect rendering.
  Tap by identifier or label, focus before `type_text`, and use `gesture` for
  scrolling. Recheck the target before using coordinates. Wait for the
  expected change with `wait_for_ui` when available or refresh the snapshot
  within a bounded wait. [Match the evidence to the claim](../../../shared/swiftui/verification.md).
- Read the returned runtime log path if present. For a reproducible crash,
  attach to the chosen app with `debug_attach_sim`, inspect `debug_stack`
  while paused, then resume and detach when done. If Swift expression
  evaluation fails, [check module paths](../../../shared/swift-toolchain.md#debugging-a-copied-build).
