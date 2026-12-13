# Async cleanup in Swift 6.4

An async function can now `await` in `defer`. The caller waits for cleanup
on return and throw. Handle cleanup errors inside the block. Each suspension
can still allow other work on the actor. Cancellation remains visible, so
prefer a plain `defer { await release() }` if release works when cancelled.

Use a cancellation shield only for bounded, essential cleanup that would
otherwise stop early. The task observes cancellation again outside the
shield. A shield cannot make an external operation succeed or terminate.
The API needs an appropriate SDK and runtime, separately from compiler
support for async defer.

```swift
#if compiler(>=6.4)
@available(iOS 27, macOS 27, tvOS 27, watchOS 27, visionOS 27, *)
nonisolated(nonsending) func withCleanup<Result>(
    _ body: nonisolated(nonsending) () async throws -> Result,
    cleanup: nonisolated(nonsending) () async -> Void
) async rethrows -> Result {
    defer {
        await withTaskCancellationShield {
            await cleanup()
        }
    }
    return try await body()
}
#endif
```

Keep a compatible path when supporting earlier compilers. Await cleanup
explicitly on both the success and error paths and preserve the original
result or error. On older OS versions design cleanup to tolerate cancellation.
Launching an unstructured task in synchronous `defer` can let the caller
return before resources are released.

Verify normal return, throwing and cancellation. Check that cleanup finishes
once before the caller resumes and that cancellation remains observable.

[Async defer](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0493-defer-async.md)
and [task cancellation shields](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0504-task-cancellation-shields.md).
