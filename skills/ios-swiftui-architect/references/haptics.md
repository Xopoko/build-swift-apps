# Feedback for completed actions

On iOS 17+ use [sensory feedback](https://developer.apple.com/documentation/swiftui/view/sensoryfeedback(_:trigger:condition:))
on a changing value. For a save, emit success only after persistence
succeeds. Using a sequence number also covers consecutive successes.

```swift
struct SaveDraftButton: View {
    let save: () throws -> Void
    let reportFailure: (any Error) -> Void
    let feedbackEnabled: Bool
    @State private var completedSaves = 0

    var body: some View {
        Button("Save") {
            do {
                try save()
                completedSaves += 1
            } catch {
                reportFailure(error)
            }
        }
        .sensoryFeedback(.success, trigger: completedSaves) { _, _ in
            feedbackEnabled
        }
    }
}
```

This example assumes a fast synchronous commit. For an asynchronous write,
update the trigger on successful completion and handle cancellation.
Keep existing UIKit feedback generators for older targets where needed.
Avoid adding duplicate feedback to standard controls. Keep the visual or
accessible status available even on devices without haptics. Verify on
supported hardware with success, failure and feedback disabled.
