---
name: swift-testing
description: Write Swift unit and integration tests, migrate XCTest cases to Swift Testing, or make async and parameterized tests deterministic.
---

# Swift Testing and XCTest

Use [Apple's migration guide](../../shared/apple-skills.md) for XCTest
conversions when installed. Match each conversion to the active toolchain
and the original test's completion semantics.

Identify the observable contract, test target, runner and nearest test.
Swift 6 toolchains bundle Swift Testing. Use it for new unit suites when
supported. Retain XCTest for UI automation and performance metrics.
Both frameworks can share a target. Prefer native assertions. For shared
assertion helpers, check [Swift 6.x behavior](references/swift-testing-versions.md)
before relying on interoperability.

## Design the smallest discriminating case

- Cover the reported failure and its closest valid neighbor. For a regression,
  reproduce the failure on the old behavior when possible.
- In Swift Testing use `#expect` for independent observations, `try #require`
  for a prerequisite, and `@Test(arguments:)` for the same invariant across
  inputs. Two collections produce every combination. Use `zip` for paired
  arguments and verify lengths when truncation would hide a case.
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

In an [Xcode MCP test session](../../shared/test-plans.md#xcode-mcp)
use `GetTestList` and `RunSomeTests` for the changed case. Check the
actual target, case and result before expanding scope.

For CLI runs prefer the project's test command. For SwiftPM use `swift test list` and
`swift test --filter '<regex>'`. Escape regex metacharacters in literal
signatures. Verify the cases selected. For Xcode use the
existing scheme, test plan and destination with `-only-testing:<identifier>`.
A zero exit can accompany an empty filter, cancellation or a warning.
SwiftPM can print separate summaries per product and framework.

When both scopes are chosen, set `PLUGIN_ROOT` to the plugin root and run
`python3 "$PLUGIN_ROOT/shared/test_plan.py" swiftpm --focus REGEX --suite SUITE_REGEX`.
Stop on inconclusive evidence. For [Xcode with bundle verification](../../shared/test-plans.md)
or [single commands](../../shared/build-evidence.md), preserve the requested
scope. Report executed cases, counts, failures and skipped coverage.

See [Apple's migration notes](https://developer.apple.com/documentation/testing/migratingfromxctest)
for framework-specific differences.
