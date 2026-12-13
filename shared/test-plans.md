# Guarded test runs

Use [test_plan.py](test_plan.py) when the task already specifies both
steps. Run it from the project directory on the build host. `PLUGIN_ROOT`
is the plugin's absolute root. For one command, custom build scripts or
an undecided next step, use the [single-command guide](build-evidence.md).

## SwiftPM

```bash
python3 "$PLUGIN_ROOT/shared/test_plan.py" swiftpm --focus 'CartTests/testTotal' --suite 'CartTests'
```

Both filters are SwiftPM regular expressions. Confirm them with `swift test list`
when necessary. Substitute `--all` for `--suite PATTERN` only for an explicitly
chosen full package run. The case pass count must match the positive summary for each runner.
Skips, reported cancellations, Swift Testing warnings, known issues, errors
and empty selections stop the run. The second command keeps
the same configuration and SwiftPM's incremental build checks.

## Xcode

```bash
python3 "$PLUGIN_ROOT/shared/test_plan.py" xcode --workspace Shop.xcworkspace \
  --scheme Shop --destination 'platform=macOS' --only ShopTests/CartTests/testTotal
```

Use `--project` for a project or omit both selectors for a standalone package.
Preserve `--test-plan`, `--configuration` and `--derived-data` when applicable.
Use `--all` in place of `--only ID` for the whole plan. The default runs
`xcodebuild test` and reads the new bundle with `xcresulttool`. Add
`--split-build` only for a separate `build-for-testing` and
`test-without-building` workflow. Both use identical settings.
Inspect any `runtimeWarnings` before treating a passing bundle as clean.
The helper returns inconclusive evidence when these warnings are present.

## Reading the result

Append `--dry-run` to preview the command arguments and conditions. Each
real invocation creates a fresh private directory. The JSON `trace` points
to the plan, step results and raw log paths. On failure, the first diagnostic
is shown inline when available. SwiftPM counts combine [reported runs](build-evidence.md)
per framework. Xcode counts come from the bundle. Confirm the selected cases
and parameter coverage independently when they matter.

Exit 0 confirms both the run and its evidence. A failed command keeps its
exit code. With successful commands, exit 1 indicates a failed bundle and
3 indicates inconclusive evidence. Check `status` and `stopped_at` before
deciding what to do next. Never broaden a filter or retry automatically.
Keep traces private and remove the temporary directory after inspection.
