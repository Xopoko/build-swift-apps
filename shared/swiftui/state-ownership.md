# SwiftUI state and identity

Locate the nearest stable owner. Bind edits to that owner. For an
observable model check the minimum OS (iOS 17 or macOS 14 for SwiftUI
Observation). Preserve existing Combine ownership on older targets.
Consult [Apple's SwiftUI guides](../apple-skills.md) for data flow or
SDK 27 [State macro](https://developer.apple.com/documentation/swiftui/state%28%29)
initialization errors. A runtime availability check cannot supply missing SDK symbols.

An initializer seeds a draft once per identity. Test both a same-record
refresh and switching records with unsaved edits. Keep initialization
cheap and separate [loading and cancellation](async-state.md) from
view construction.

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
