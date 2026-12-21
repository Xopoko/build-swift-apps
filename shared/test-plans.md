# Guarded test runs

For a CLI run use [test_plan.py](test_plan.py) when the task specifies both
steps. Run it from the project directory on the build host. `PLUGIN_ROOT`
is the plugin's absolute root. For one command, custom build scripts or
an undecided next step, use the [single-command guide](build-evidence.md).

## Xcode MCP

For an interactive test in an [Xcode workspace](xcode-mcp.md#workspace),
check the active scheme, destination and plan. Use this path when it
matches the requested runner. Preserve CLI filters and CI commands for
reproduction. Run just one path.

1. Use `GetTestList` and verify the intended case is enabled. When
   truncated, search `fullTestListPath` on the host. A display name or
   source method name can differ from the runner's identifier.
2. Pass the discovered `targetName` and exact `identifier` as
   `tests[].targetName` and `tests[].testIdentifier` to `RunSomeTests`.
   Preserve punctuation, parameterization and parentheses. For example,
   given an enabled test with identifier `CartTests/testTotal()`, use

   ```json
   {"tests":[{"targetName":"ShopTests","testIdentifier":"CartTests/testTotal()"}]}
   ```

   Add the current `workspaceIdentifier` when supported. Reserve
   `RunAllTests` for a requested full run of the active plan. Never
   broaden the run to work around an unmatched selector.
3. Check scheme, plan, target and returned case states. Inspect
   `fullSummaryPath` for truncated results. Distinguish skipped, not run,
   expected failures and cancellation. Require the selected case to
   actually pass before claiming a fix. Use the returned `xcresultBundlePath`
   with [result queries](build-evidence.md#result-bundles) when needed.
   Preserve the first failure and avoid retries after ambiguous completion.
   If a fresh CLI bundle or explicit result path is required, use the
   [guarded Xcode command](#xcode) below from the start.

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

### Selected tests

Repeat `--only` for a known set. Preserve the full Swift Testing method
signature. If a specific argument must run, use its unique, non-sensitive
`Arguments` label from a previous result for the same test. For example:

```bash
python3 "$PLUGIN_ROOT/shared/test_plan.py" xcode --scheme Shop \
  --destination 'platform=macOS' --only ShopTests/Cart/testTotal \
  --only 'ShopTests/Limits/check(value:)' \
  --expect-argument 'ShopTests/Limits/check(value:)=2'
```

After a passing summary the helper reads the executed test tree for the
same bundle. A target or suite selector requires a passed descendant.
Each method needs its own match. Each expected label must occur once
under its method. This checks presence, not complete parameter coverage.
For a complete matrix supply every expected label or inspect the results
manually. Multiple devices or plan configurations require separate review.
`--all` keeps the summary check without claiming individual coverage.

For CLI discovery use the same scheme and plan with
[`-enumerate-tests`](https://developer.apple.com/documentation/xcode-release-notes/xcode-15-release-notes)
without selectors. A filtered inventory can disagree with execution. In
Xcode 27.2 (27B52), Apple Swift 6.4.2, macOS SDK 27.2 on arm64 macOS
27.2.1, `test-without-building` listed a selected parameterized method as
disabled during filtered enumeration, then ran all three arguments.
Check the executed nodes before dropping a test or changing the plan.

## Reuse and selection

A `test-without-building` run does not check whether its products are
current. Reuse a `build-for-testing` result only when sources, resources,
project files, packages, scheme, test plan, configuration, SDK, build
settings and destination platform have not changed since that build. Use
the same derived data path, or the `.xctestrun` file from that build
with `-xctestrun`. Otherwise rebuild. `--split-build` above builds and
tests in one invocation, so it never reuses older products.

`-only-testing`, `-skip-testing` and `-only-test-configuration` choose
tests at test time. When later runs need different selections, build
for testing without a selector. Xcode does not select tests from changed
files. To choose tests, map each changed test file to its identifiers
from the enumerated inventory. Map each changed source file to the suites
that exercise it. For changes to project, scheme, plan, package, shared
fixtures or resources, or when the mapping is unclear, run the whole plan.
Report a changed-file selection as partial coverage.

### Parallel workers

`-parallel-testing-enabled`, `-parallel-testing-worker-count` (exact) and
`-maximum-parallel-testing-workers` override the scheme. XCTest spreads
test classes across runner processes, which can run on Simulator clones.
Swift Testing also runs tests in parallel within a process unless the
run disables parallel testing or they are `.serialized`. Execution order is undefined. Tests that share files,
defaults, keychain items, ports or a server need their own fixtures. To
check a suspected isolation failure, rerun the same selection once with
`-parallel-testing-enabled NO` and compare the result bundles with the
[inspector](build-evidence.md#result-bundles). Keep worker settings
identical when comparing durations.

## Reading the result

Append `--dry-run` to preview the command arguments and conditions. Each
real invocation creates a fresh private directory. The JSON `trace` points
to the plan, step results and raw log paths. On failure, the first diagnostic
is shown inline when available. SwiftPM counts combine [reported runs](build-evidence.md)
per framework. Xcode counts come from the bundle. `verified_selectors`
counts confirmed selectors, which can include a suite or a whole target.

Exit 0 confirms both the run and its evidence. A failed command keeps its
exit code. With successful commands, exit 1 indicates a failed bundle and
3 indicates inconclusive evidence. Check `status` and `stopped_at` before
deciding what to do next. Never broaden a filter or retry automatically.
Keep traces private and remove the temporary directory after inspection.
