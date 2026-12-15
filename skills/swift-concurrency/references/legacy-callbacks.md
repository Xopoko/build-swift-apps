# A Swift 6 callback traps on delivery

Check the signature, delivery queue and language mode on **both** sides.
For example, a library named Legacy in Swift 5 mode with minimal checking
can accept a synchronous escaping callback and invoke it off the main actor.

```swift
import Dispatch

public func deliver(_ callback: @escaping (Int) -> Void) {
    DispatchQueue.global().async { callback(42) }
}
```

In a Swift 6 `@MainActor` function, `deliver { value in render(value) }`
can compile because the parameter lacks `@Sendable` and the closure inherits
the caller's isolation. The signature erases that isolation. Under
[SE-0423](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0423-dynamic-actor-isolation.md)
the runtime can stop at closure entry on the wrong executor, before
`render` runs. A synchronous call cannot hop automatically. Check the
callback and caller frames around the executor check. An escaping parameter
alone says nothing about which executor invokes it.

Enable complete checking on the Swift 5 library to expose the capture.
If you own the API, declare an arbitrary-queue callback `@Sendable` and
recheck consumers. For guaranteed UI delivery, express `@MainActor` in
the function type and arrange delivery there. Neither `@preconcurrency`
nor `MainActor.assumeIsolated` moves work to another executor.

For the unchanged library above, make the **outer callback** explicitly
`@Sendable`. Transfer the value and update UI after resuming on the actor.
Putting a task inside an implicitly isolated callback can be too late.

```swift
import Legacy

@MainActor
func loadValue() async -> Int {
    await withCheckedContinuation { continuation in
        deliver { @Sendable value in
            continuation.resume(returning: value)
        }
    }
}
```

This adapter requires exactly one completion, including on cancellation.
For repeated events use a stream with explicit termination and teardown.
Test actual off-actor delivery, verify the UI update on the intended actor
and exercise cancellation before publishing. A successful build alone
cannot exercise the runtime check.
