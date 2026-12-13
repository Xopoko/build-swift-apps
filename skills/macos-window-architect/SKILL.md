---
name: macos-window-architect
description: Fix macOS SwiftUI window identity, opening, restoration, placement, title bars, drag regions and borderless windows.
---

# macOS Window Architect

Trace the scene declaration, opening call and saved state. Reproduce the
specific lifecycle transition before changing window behavior.

- Use a unique `Window` ID for one instance. Use a `WindowGroup` for
  independent windows. For a data-driven group, open with a stable value
  and handle a missing or deleted record.
- Distinguish initial launch, explicit opening, reopening and restoration.
  Preserve existing restoration and minimize behavior unless the task calls
  for changing them. Check default placement separately from zoom.
- Keep a meaningful title for menus and accessibility. If hiding the title
  bar removes dragging, provide a non-control drag area and keep close and
  keyboard actions reachable. See [macOS 15+ examples](references/window-modifiers.md).
- For panel or responder behavior that requires AppKit, see
  [window and panel integration](../macos-appkit-bridge/references/window-panels.md).

For an [Xcode run](../../shared/xcode-runtime.md#launch-and-debugger)
check the PID and launch reference before comparing restoration events.
A second launch can change the very state under investigation.

For multiwindow bugs open two different records, edit one and switch focus.
Check command routing, sheets and menu-bar extras against the owning scene.
Move between Spaces, enter and leave fullscreen, close the auxiliary window,
then reopen. Verify independent drafts, placement and keyboard focus with
[window-specific evidence](../macos-runtime-debugger/SKILL.md#verify-a-mac-interaction).

In the running app, reopen the same window twice and test the
relevant resize, drag or relaunch path. Report the observed number of
windows, focus or restored state and any unverified display setup.
