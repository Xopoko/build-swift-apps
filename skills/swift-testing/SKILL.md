---
name: swift-testing
description: Write Swift unit and integration tests, migrate XCTest cases to Swift Testing, or make async and parameterized tests deterministic.
---

# Swift Testing and XCTest

Identify the observable contract, test target, runner, toolchain and nearest
existing test. Preserve the project's framework for small additions. For new
unit suites on supported toolchains, consider Swift Testing. Retain XCTest
for UI automation and XCTest performance metrics. A target can contain both.
Keep assertions from each framework inside tests run by that framework.

## Design the smallest discriminating case

- Cover the reported failure and its closest valid neighbor. For a regression,
  reproduce the failure on the old behavior when possible.
- In Swift Testing use `#expect` for independent observations, `try #require`
  for a prerequisite, and `@Test(arguments:)` for the same invariant across
  inputs. Use the existing testable import and access boundaries.
- Tests can run concurrently. Give each test its own dependencies, paths,
  defaults and clock. Serializing a suite leaves unrelated suites free to run.
- Await completion or drive the operation through a controlled callback,
  stream or clock. Swift Testing checks `confirmation` when its body returns.
  Keep the body alive through the event. In async XCTest use
  `await fulfillment(of:timeout:)` where available. Avoid timing sleeps.
- When migrating, preserve setup, cleanup, expected failures, assertion
  strength and test-plan membership. Check discovery before removing an old
  test, particularly with explicit Xcode selectors or CI filters.

## Prove execution

Prefer the project's test command. For SwiftPM use `swift test list` to find
the actual identifier, then `swift test --filter '<regex>'`. For Xcode use the
existing scheme, test plan and destination with `-only-testing:<identifier>`.
Check the actual cases in the result bundle or runner output. A zero exit
with no matching test is inconclusive. Mixed runs can print an empty XCTest
summary before Swift Testing starts.

When both scopes are chosen, set `PLUGIN_ROOT` to the plugin root and run
`python3 "$PLUGIN_ROOT/shared/test_plan.py" swiftpm --focus REGEX --suite SUITE_REGEX`.
Stop on inconclusive evidence. For [Xcode with bundle verification](../../shared/test-plans.md)
or [single commands](../../shared/build-evidence.md), preserve the requested
scope. Report executed cases, counts, failures and skipped coverage.

See [Apple's migration notes](https://developer.apple.com/documentation/testing/migratingfromxctest)
for framework-specific differences.
