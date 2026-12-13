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
