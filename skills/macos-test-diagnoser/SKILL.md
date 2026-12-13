---
name: macos-test-diagnoser
description: Diagnose failed, skipped or flaky macOS XCTest and Swift Testing runs in Xcode or SwiftPM.
---

# macOS Test Diagnoser

Start with the failing command, log or result bundle. Run macOS targets on
a Mac with the project's toolchain. Preserve the scheme, test plan, host app,
configuration and destination that reproduced the issue.

- **No tests ran.** Check the first build, signing or host launch failure.
  Verify filters against `swift test list` or the Xcode scheme's enabled tests.
  A zero exit can mean no matching cases. A zero XCTest count can coexist
  with a successful Swift Testing run.
- **Assertion or crash.** Isolate the first failed expectation or crashing
  frame. Trace inputs through fixtures, shared state and actor boundaries.
  Check entitlements or permissions when the host behaves differently.
- **Intermittent failure.** Compare an isolated rerun with the original suite
  order and parallelism. Check timeouts, shared files, clocks and uncancelled
  work. Preserve the initial failure even when a retry passes.

Reproduce with `swift test --filter 'Suite/testName'` (a regular expression)
or `xcodebuild test` with `-only-testing:Target/Suite/testName`. Use the
[summary helper and result bundle queries](../../shared/build-evidence.md)
for noisy runs. SwiftPM also supports `--xunit-output` for XML reports.

After a fix, rerun the case and affected suite within the requested scope.
Use a [guarded run](../../shared/test-plans.md) when both filters are known
or an Xcode test needs bundle verification. Report the scope, executed,
failed and skipped cases where available, evidence for the cause, and any
remaining uncertainty. For XCUIApplication interaction failures, use
`xcode-ui-test-stabilizer`.
