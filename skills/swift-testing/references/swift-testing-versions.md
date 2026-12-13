# Swift Testing across Swift 6.x

Check the [toolchain and target](../../../shared/swift-toolchain.md),
including the test host and the package's tools version. The language
mode alone does not establish which test APIs or runner options exist.

## Migrating assertions

Before Swift 6.4, a helper from the other framework could lose assertion
failures. Keep the framework-specific assertion in the test and share the
calculation. Swift 6.4 adds [targeted interoperability](https://github.com/swiftlang/swift-evolution/blob/main/proposals/testing/0021-targeted-interoperability-swift-testing-and-xctest.md).
Check for `SWIFT_TESTING_XCTEST_INTEROP_MODE` in the test environment.

- Under SwiftPM 6.4, a package with tools version below 6.4 defaults to
  limited interoperability. An `XCTAssert` failure inside `@Test` can surface
  as a **warning** with exit zero. Tools version 6.4 defaults to complete
  interoperability, which reports that failure as an error.
- A failing `#expect` in XCTest is reported in both modes. Keep XCTest
  lifecycle methods and Swift Testing traits in their own framework.
- For a suspicious helper, verify a controlled failing input in the actual
  runner and restore the intended expectation. When migrating, prefer replacing
  an incompatible assertion over changing package defaults or muting failures.

## Deferred callbacks

When replacing an expectation, identify what completes the operation.
If the API schedules a callback and returns, starting it inside
[`confirmation`](https://developer.apple.com/documentation/testing/testing-asynchronous-code)
can finish the check before delivery. Await the operation inside the
closure. For example, when the caller can join the work:

```swift
import Testing

@MainActor
func schedule(_ callback: @escaping @MainActor () -> Void) -> Task<Void, Never> {
    Task { @MainActor in callback() }
}

@Test @MainActor
func deferredDelivery() async {
    await confirmation("delivery") { @MainActor confirm in
        let pending = schedule { confirm() }
        await pending.value
    }
}
```

If no completion handle exists, drive a controlled dependency or retain
the bounded XCTest wait until the event can be observed reliably. Preserve
timeouts, cancellation and over-fulfillment checks. Avoid timing sleeps.

## Choosing an API

- For shared setup on Swift 6.1+, a [test scoping trait](https://github.com/swiftlang/swift-evolution/blob/main/proposals/testing/0007-test-scoping-traits.md)
  can wrap a test or each argument. Keep task-local dependencies inside that
  scope and release resources even on throws.
- On a supported Swift 6.2+ host, use an [exit test](https://github.com/swiftlang/swift-evolution/blob/main/proposals/testing/0008-exit-tests.md)
  to verify a process trap. Use `#expect(throws:)` for a thrown error.
- [Swift 6.3](https://www.swift.org/blog/swift-6.3-released/) adds
  `try Test.cancel()` after execution starts and
  `Issue.record("...", severity: .warning)` for non-failing observations.
  Record why coverage was lost. Keep failed requirements as errors.
- In [Swift 6.4](https://www.swift.org/blog/swift-6.4-released/), use
  `CustomTestReflectable` to limit noisy value dumps. Review attachments
  and logs separately before sharing.

## Reproducing a flaky Swift Testing case

When `swift test --help` advertises both flags, run a bounded diagnostic
on the selected test. Preserve the first failure and its inputs.

```bash
swift test --filter 'CartTests/checkout' --maximum-repetitions 5 --repeat-until fail
```

[Swift 6.4 repetition](https://github.com/swiftlang/swift-evolution/blob/main/proposals/testing/0024-per-test-case-repetitions.md)
operates per case. Count iterations separately from test declarations.
Check the runner's selected cases and reproduce the original schedule
before drawing conclusions about cross-test interference.
