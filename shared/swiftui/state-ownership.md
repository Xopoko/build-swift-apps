# SwiftUI state and identity

Match the target's deployment minimum, SDK and isolation settings. A runtime
availability check cannot make an older SDK recognize a new symbol.

| Lifetime or input | Typical choice |
| --- | --- |
| Local draft or selection | Private `@State` on the nearest common owner |
| Read-only child or user action | Value or callback |
| Child edits a parent value | `@Binding` |
| Owned `@Observable` model on iOS 17 / macOS 14 or newer | `@State` |
| Injected observable | Plain property, or `@Environment(Model.self)` when an ancestor installs it. Use `@Bindable` for member bindings |
| Existing Combine `ObservableObject` | `@StateObject` at the owner, `@ObservedObject` for injection, `@EnvironmentObject` for shared ancestors |

- Xcode 27 builds use the [State macro](https://developer.apple.com/documentation/swiftui/state%28%29) and initialize class state once per identity. Earlier tools use the property wrapper. Keep initialization cheap and free of side effects on either toolchain.
- Incoming values can change while the identity stays the same. A state initializer seeds a draft, it does not synchronize edits. Decide when drafts reset and test switching records with unsaved changes.
- Read observable properties near the view that uses them. Nested observable models are fine. Preserve the existing observation system unless migration serves the task. See [Apple's migration guide](https://developer.apple.com/documentation/swiftui/migrating-from-the-observable-object-protocol-to-the-observable-macro).
- Keep UI mutations on the owning actor. Check isolation before moving work into a task. Creating a task in a main-actor context can still run expensive synchronous work there. See [load lifecycle](async-state.md) for cancellation and stale responses.

## Observing outside the view tree

SwiftUI tracks observable reads in `body`. Use a separate observer when
a non-view consumer needs updates, such as a menu owned by AppKit.

- The original `withObservationTracking` is one-shot and notifies before a
  change. Reading synchronously in its change callback can return old data.
- With Swift 6.2 and Apple OS 26+, `Observations` can stream snapshots to
  an async consumer. Tie iteration to a cancellable lifetime. Intermediate
  changes can coalesce.
- With Swift 6.4 and Apple OS 27+, `withContinuousObservation` can deliver
  the initial value and track subsequent changes. Read the observed property
  inside the closure. Retain the noncopyable token for the desired lifetime.
  Cancelling or dropping it ends observation.

```swift
import Observation

#if compiler(>=6.4)
@MainActor @Observable
final class ItemCount {
    var value = 0
}

@available(macOS 27, iOS 27, tvOS 27, watchOS 27, visionOS 27, *)
@MainActor
func observeCount(
    _ count: ItemCount,
    render: @escaping @MainActor (Int) -> Void
) -> ObservationTracking.Token {
    withContinuousObservation(options: [.didSet]) { _ in
        render(count.value)
    }
}
#endif
```

Await an initial delivery before testing changes. Immediate cancellation
can precede that first callback. Avoid capturing the owner of the token
strongly in `render`. For exact event history, record changes at the writer.
See [Observation in Swift 6.2](https://www.swift.org/blog/swift-6.2-released/)
and the [6.4.3 token and callback implementation](https://github.com/swiftlang/swift/blob/swift-6.4.3-RELEASE/stdlib/public/Observation/Sources/Observation/ContinuousObservation.swift).
