# Isolation and execution in Swift 6.2+

## Read the effective settings

- **Default actor.** Xcode's `SWIFT_DEFAULT_ACTOR_ISOLATION`, SwiftPM's
  `.defaultIsolation(MainActor.self)` (tools 6.2+) or the compiler's
  `-default-isolation MainActor` changes inference for the module. The
  compiler defaults to nonisolated. A project template may choose MainActor.
  Check explicit annotations, inheritance and protocol inference too.
- **Upcoming features.** Xcode's `SWIFT_APPROACHABLE_CONCURRENCY` enables
  a group of features independently of the default actor. In SwiftPM,
  inspect each target's `swiftSettings`. Swift 6.3+ compilers recognize
  `.enableUpcomingFeature("ApproachableConcurrency")`. For a Swift 6.2
  compiler check the individual features. An unknown flag can be silently
  ignored. Probe the specific behavior inside the affected target with
  `#if hasFeature(NonisolatedNonsendingByDefault)` or
  `#if hasFeature(InferIsolatedConformances)`.
- **Protocol witnesses.** A synchronous nonisolated requirement needs
  access to safe state from any isolation domain. If every use is UI-bound,
  Swift 6.2+ permits an isolated conformance such as
  `class Row: @MainActor RowPresenting` on a main-actor type. Verify generic
  consumers too. A conformance used across actors may need a separate
  Sendable value or an async requirement instead.

## Choose where async work runs

A plain nonisolated async function switches off the caller's actor under
the earlier rules. With `NonisolatedNonsendingByDefault` enabled, it stays
with the caller's isolation. Swift 6.2+ can express that intent explicitly
with `nonisolated(nonsending)`. Inspect the module defining the callee.

For measured CPU work that should leave the actor, pass Sendable inputs to
an `@concurrent` async function. This changes execution within the same task.
A `Task { ... }` created in actor-isolated code can inherit that isolation.
`Task.detached` also changes the task lifetime and inherited context.

```swift
#if compiler(>=6.2)
@concurrent
func indexWords(_ words: [String]) async throws -> [String: Int] {
    var counts: [String: Int] = [:]
    for word in words {
        try Task.checkCancellation()
        counts[word, default: 0] += 1
    }
    return counts
}
#endif
```

## Concurrent first-use crashes

If a symbolicated crash implicates concurrent initialization of the same
type metadata, check [the Swift 6.4.3 IRGen fix](https://github.com/swiftlang/swift/pull/94257).
Record which compiler built the affected module, including a binary framework.
Rebuild it with a toolchain containing the fix and repeat the same cold-start
workload at the original optimization level. Use separate build directories.
Changing the runtime alone leaves the generated code in place. A metadata
frame alone cannot establish the cause. Check application races as well.

## References

[Build settings](https://developer.apple.com/documentation/xcode/build-settings-reference),
[compiler group expansion](https://github.com/swiftlang/swift/blob/swift-6.3-RELEASE/lib/Frontend/CompilerInvocation.cpp#L996-L1003),
[async isolation](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0461-async-function-isolation.md)
and [isolated conformances](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0470-isolated-conformances.md).
