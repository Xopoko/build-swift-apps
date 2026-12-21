---
name: swift-testing
description: Write Swift unit tests, migrate XCTest, diagnose async or parameterized tests and verify selected cases or metrics in Xcode results.
---

# Swift Testing and XCTest

For existing results use [the inspector](../../shared/build-evidence.md#result-bundles) first.
Use `attachments --first-failure` for the summary and files in one call.
Run any extra `xcresulttool` queries on a private copy to preserve the original.

Use [Apple's migration guide](../../shared/apple-skills.md) for XCTest
conversions when installed. Match each conversion to the active toolchain
and the original test's completion semantics.

Swift Testing and XCTest can share a target. Keep XCTest for UI automation
and [performance measurements](../../shared/build-evidence.md#result-bundles).
For shared assertions check [framework interoperability](references/swift-testing-versions.md).

## Design the smallest discriminating case

- Cover the reported failure and its closest valid neighbor. For a regression,
  reproduce the failure on the old behavior when possible.
- In Swift Testing use `#expect` for independent observations, `try #require`
  for a prerequisite, and `@Test(arguments:)` for the same invariant across
  inputs. Two collections produce every combination. Use `zip` for paired
  arguments and verify lengths when truncation would hide a case.
- If a macro expansion reports an immutable `$0` for a mutating call,
  evaluate the call once into a local value, then assert its result and
  the observable state change.
- Tests can run concurrently. Give each test its own dependencies, paths,
  defaults and clock. Serializing a suite leaves unrelated suites free to run.
- Await completion or drive the operation through a controlled callback,
  stream or clock. `confirmation` checks the count when its body returns.
  [Wait for deferred delivery inside it](references/swift-testing-versions.md#deferred-callbacks).
  In async XCTest use
  `await fulfillment(of:timeout:)` where available. Avoid timing sleeps.
- When migrating, preserve setup, cleanup, expected failures, assertion
  strength and test-plan membership. Check discovery before removing an old
  test, particularly with explicit Xcode selectors or CI filters.

## Controlled dependencies

- Inject only what varies. A closure can supply time or a single async
  request. Use a small protocol for related operations and put the real
  file system, network or model behind that boundary. Keep production
  defaults at the composition root.
- Script success, rejection, cancellation and delayed completion. Record
  calls in a test-owned actor when tasks overlap. Use continuations or a
  controlled stream to deliver results out of order. Avoid shared mutable
  mock registries and network access in unit tests.
- Pair a fake store with a round trip in a unique temporary directory.
  Reopen from disk after a failed write and compare observable state.
  For payments use [local StoreKit tests](../storekit-purchases/references/testing.md).

## Prove execution

For an existing bundle, [inspect counts, compare cases or export attachments](../../shared/build-evidence.md#result-bundles)
before scheduling more tests. Keep the exact path from its runner.

In an [Xcode MCP test session](../../shared/test-plans.md#xcode-mcp)
use `GetTestList` and `RunSomeTests` for the changed case. Check the
actual target, case and result before expanding scope.

For CLI runs prefer the project's test command. For SwiftPM use `swift test list` and
`swift test --filter '<regex>'`. Escape regex metacharacters in literal
signatures. Verify the cases selected. For Xcode use the
existing scheme, test plan and destination with `-only-testing:<identifier>`.
A zero exit can accompany an empty filter, cancellation or a warning.
SwiftPM can print separate summaries per product and framework.

For [selected Xcode tests](../../shared/test-plans.md#selected-tests) verify
each requested identifier in the executed tree. One matching test can hide
another unmatched selector. For a fixed SwiftPM focus and suite use the
[guarded plan](../../shared/test-plans.md#swiftpm). For noisy single runs
use the [summary helper](../../shared/build-evidence.md#one-command).

See [Apple's migration notes](https://developer.apple.com/documentation/testing/migratingfromxctest)
for framework-specific differences.
