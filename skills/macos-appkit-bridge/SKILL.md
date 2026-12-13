---
name: macos-appkit-bridge
description: Bridge macOS SwiftUI and AppKit for representables, NSWindow or NSPanel, responder chains, menus and drag/drop.
---

# macOS AppKit Bridge

Locate the missing behavior and the existing owner. Preserve the app's
direction of integration. Native SwiftUI scenes and commands often cover
simple window presentation and menu actions.

- Wrap one control with `NSViewRepresentable`. Use
  `NSViewControllerRepresentable` for controller lifecycle and presentation.
  For a gesture alone check `NSGestureRecognizerRepresentable` on macOS 26+.
- For AppKit-owned apps, embed SwiftUI content with `NSHostingView` or
  `NSHostingController`. For whole scenes check `NSHostingSceneRepresentation`
  against the SDK and deployment target. See [SwiftUI updates](https://developer.apple.com/documentation/updates/swiftui).
- Keep UI access on the main actor. Refresh bindings and callbacks when the
  wrapper updates, avoid sending a programmatic edit back as user input,
  and detach delegates, observers and timers on teardown.

See [representables](references/representables.md), [windows and panels](references/window-panels.md),
[responders and menus](references/responder-menus.md) or [drag and pasteboard](references/drag-drop-pasteboard.md)
for the specific boundary.

For focus and delegate bugs use the [attached Xcode debugger](../../shared/xcode-runtime.md#launch-and-debugger)
to identify the live window, responder and callback order. A canvas
render cannot establish event delivery.

Build and test both directions of data flow. Change the selected record
while the control is visible, edit it and reopen the window. Check for
stale callbacks, duplicate events, focus loss and updates after dismissal.
Report the boundary, observed behavior and untested lifecycle cases.
