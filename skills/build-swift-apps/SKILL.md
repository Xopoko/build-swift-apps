---
name: build-swift-apps
description: Develop and ship Swift apps with Xcode, SwiftPM, MCP, SwiftUI, AppKit, Simulator, physical devices, Instruments, Swift migration, concurrency, localization, tests, Tuist, StoreKit and App Store Connect.
---

# Build Swift Apps

Answer simple questions from supplied evidence directly. For logs and
state dumps, read the input before opening guides. Keep audits and plans
read-only. Preserve project commands, minimum OS and Swift mode.
Skip unrelated tasks.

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
- For Settings > Developer on a physical iPhone, read
  [iphone-developer-settings](../iphone-developer-settings/SKILL.md) first.
  Preflight with `python3 "$PLUGIN_ROOT/shared/apple.py" developer-settings --device "iPhone Air" --check`.
  Run its signed XCUITest only on explicit request to inspect that screen.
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
