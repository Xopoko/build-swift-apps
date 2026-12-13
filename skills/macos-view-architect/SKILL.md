---
name: macos-view-architect
description: Split macOS SwiftUI root views while preserving window state, focused commands, toolbars and AppKit boundaries.
---

# macOS View Architect

Extract independent pieces with explicit values, bindings and actions.
Keep the window root responsible for its selection, drafts and inspector.
Use [state and identity](../../shared/swiftui/state-ownership.md) for a
change in ownership.

- Leave Settings, utility windows and menu bar extras at their scene boundaries.
- Keep toolbar placement and focused values visible to existing command
  handlers. Keep AppKit delegates and observers tied to the wrapped view.
- Build and verify the split with two windows when supported. Select different
  rows in each, switch focus, invoke the shortcut and close one window.
  Check which selection changed and whether the remaining window still works.
  Distinguish source checks from interactions actually exercised.
