---
name: swiftui-view-architect
description: Translate Figma designs and refactor SwiftUI views and macOS window roots while preserving state, focus, commands and behavior.
---

# SwiftUI View Architect

For a [Figma handoff](references/design.md) map the design system and
verify the requested direction. For API modernization use the installed
[Apple SwiftUI guide](../../shared/apple-skills.md), inspect deprecations
in the target SDK and preserve deployment fallbacks. Compile changed
examples and compare visible behavior before retiring an older API.

- Trace the parent inputs, state lifetimes and actions before extraction.
  Pick a concrete behavior to preserve, such as a draft surviving a list update.
- Extract independent sections into views using the project's file layout.
  Pass values for display, bindings for edits and callbacks for actions.
  Keep model and service work outside `body`.
- Check [state and identity](../../shared/swiftui/state-ownership.md) when
  moving an owner. Changing a branch, a row ID or the view carrying a
  [task](../../shared/swiftui/async-state.md) can reset a draft or restart work.
- Compare the same [preview variant](../../shared/xcode-runtime.md#preview)
  before and after a structural layout change.
- [Replay the behavior](../../shared/swiftui/verification.md) on the rebuilt
  target. Trigger the parent update with an active selection or draft and
  check its contents, focus and navigation state afterward.

## Mac windows and commands

Keep selection, drafts and inspectors scoped to the owning window. Leave
Settings, utility windows and menu bar extras at their scene boundaries.
Preserve toolbar placement, focused values and the lifetime of AppKit
delegates and observers. For a multiwindow regression, give two windows
different selections, switch focus, invoke the shortcut and close one.
Check the affected selection and the surviving window. For a new scene
or command use [macOS SwiftUI](../macos-swiftui-architect/SKILL.md).
