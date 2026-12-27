---
name: build-swift-apps
description: Develop and ship Swift apps with Xcode, SwiftPM, MCP, SwiftUI, AppKit, Simulator, physical devices, Instruments, Swift migration, concurrency, localization, tests, Tuist, StoreKit and App Store Connect. Use for real iPhone app and game testing, Device Interaction selection errors, UI automation failures, FPS, GPU overlays, hangs, background relaunches, network simulation, link diagnostics and sandbox purchases.
---

# Build Swift Apps

Answer simple questions from supplied evidence directly. For logs and
state dumps, read the input before opening guides. Keep audits and plans
read-only. Preserve project commands, minimum OS and Swift mode.
Skip unrelated tasks.

## Physical iPhone testing

For a physical iPhone or iPad, check [device input](../ios-device-debugger/SKILL.md#physical-device-input)
before starting a Device Interaction session. If the tool offers only
simulators, skip session retries. Keep the requested hardware for app
launches and UI tests. Diagnose a selection error from the returned
list without opening Settings.

Before a real iPhone playtest, app verification, UI test, reproduction or
performance run, read [iPhone Developer Settings](../iphone-developer-settings/SKILL.md)
once alongside the primary workflow. Do this even if the request only names
the app, game, device or symptom. Apply it when the physical destination
becomes known mid-task as well.

Before each physical iPhone test, set DEVICE to the selected phone's exact
model or unique local ID. From the project directory run
`python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "$DEVICE" --recover`.
With no pending journal this needs no build or UI. For tests that need
temporary controls, use the guide's `--temporary` wrapper instead. It
includes recovery. Choose the fewest relevant controls without asking
again. Stop on blocked recovery or missing permissions. Verify and report
changes and restoration.

Use this guide first for questions about on-device controls or overrides,
including blocked UI automation, unexpected FPS overlays, forced cold
starts, simulated packet loss, link diagnostics and sandbox accounts.
Consulting the guide needs no phone access. Reserve standalone inspection
for explicit requests. Skip this workflow for Simulator work, saved traces, source-only
reviews and simple pairing, installation or Developer Mode status checks.

## Specialist shortcuts

Run one matching command first. Combine reads. Stop when the output
answers the question. Skip redundant probes, guides and custom parsers.
Reuse in wrappers if available. From the project use [apple.py](../../shared/apple.py)
with PLUGIN_ROOT two directories above this skill.

```text
python3 "$PLUGIN_ROOT/shared/apple.py" COMMAND ...
```

- `swift-testing` xcresult: these commands run xcresulttool on a copy.
  Never query originals directly (even reads can create database.sqlite3).
  Use `summary FILE --finished` for counts, error types and locations.
  Compiler diagnostics alone do not prove a crash. Never dump raw logs.
  Filter locally for any missing evidence.
  Use `compare NEW --baseline OLD --finished` for counts, fixed and missing
  tests and metrics. Use `attachments FILE --finished --first-failure`
  for counts, error and files. Read each `attachments[].name` relative to
  `output` before removing that export. If the writer is running, replace
  `--finished` with `--owner-pid PID`.
- Direct bundle check: `product BUILT.app INSTALLED.app [--resource RELPATH]`
  checks code including Debug dylibs. [Process proof](../../shared/verify-product.md) is separate.
- `swift-localization` audit: `catalog --source PATH --built APP --locale LANG`.
  Handle a single translation or plural directly.
- `ios-simulator-debugger`: `sim --udid ID [--bundle-id ID] [--timeout SEC]`.
- `ios-device-debugger` physical: `device --device NAME` needs `xcrun -f devicectl`.
  Use this for Developer Mode status. With restricted test doubles use only supported read-only queries.
- `iphone-developer-settings`: `developer-settings --device "iPhone Air" --check`
  checks readiness. Plain reads and `--check` leave settings unchanged.
- New Instruments trace: `record --template NAME --attach PID --output TRACE` takes
  all `xcrun xctrace record` options and removes its private TMPDIR on exit.
- `apple-performance-benchmark`: `toc --trace PATH`, `table --xml FILE --schema NAME --column FIELD --where KEY=VALUE --budget MS`.
- Intervals: `frames FILE --unit UNIT [--json-path a.b] [--budget MS]`.
  Input ns/us/ms/s. Output ms, nearest rank, counts strictly over budget.
  Check power and thermal conditions. `--timestamps` requires increasing
  values. CI can use `--strict-lines --expect-count N --json` for one
  finite number per line and N intervals. Stats are in groups.all.
- `xcode-build-resources`: `inspect --path DIR`, `run --path DIR --wait SEC -- COMMAND`
  resolves symlinks and preserves exit codes. Parent and child paths
  block each other. For equality-only locks use a separate lock per
  resolved directory instead. Share `--lock-dir DIR` before `--` across jobs.
- `macos-swiftpm-runner` scratch contention: `run --isolated -- swift test`.
- `swift-migration` Xcode and SDKs: `environment`.

Use `COMMAND --help` for flags. Put `--full` first for details. Read status
even on nonzero exit. Keep private data local.

## Other work

For the matched checkout prefer [Xcode MCP](../../shared/xcode-mcp.md).
Check live tools on the executor. Reuse sessions. For file flags use
`GetFileCompilerFlags`. Select tests from `GetTestList` (fullTestListPath
if truncated), then `RunSomeTests`. For [device input](../../shared/xcode-runtime.md#device-input)
keep synthesis and cleanup on one capable host. Use DocumentationSearch
and check SDK availability. Keep [Apple skills](../../shared/apple-skills.md) optional.

Choose one index, then the named sibling's SKILL.md, even if only this
router is listed. Read only the relevant section.

- [Development, UI, tests, runtime, devices, profiling, remote builds](references/development.md)
- [Build speed, SwiftPM graph, API compatibility, Tuist](references/builds.md)
- [Distribution, signing, review, store operations, RevenueCat](references/release.md)

Handle [bridge checks](../../docs/INSTALL.md#mcp-servers) directly.
