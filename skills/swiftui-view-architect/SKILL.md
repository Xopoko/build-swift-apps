---
name: swiftui-view-architect
description: Split oversized SwiftUI views and untangle state or domain logic while preserving behavior across platforms.
---

# SwiftUI View Architect

- Trace the parent inputs, state lifetimes and actions before extraction.
  Pick a concrete behavior to preserve, such as a draft surviving a list update.
- Extract independent sections into views using the project's file layout.
  Pass values for display, bindings for edits and callbacks for actions.
  Keep model and service work outside `body`.
- Check [state and identity](../../shared/swiftui/state-ownership.md) when
  moving an owner. Changing a branch, a row ID or the view carrying a
  [task](../../shared/swiftui/async-state.md) can reset a draft or restart work.
- Build the changed target and replay the behavior. Check navigation,
  selection or focus through the relevant parent update. Report any behavior
  that changed and any checks that could only be reviewed in source.
