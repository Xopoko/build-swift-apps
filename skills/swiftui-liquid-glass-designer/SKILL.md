---
name: swiftui-liquid-glass-designer
description: Adopt or review SwiftUI Liquid Glass in iOS, iPadOS and macOS apps, including custom controls and older OS fallbacks.
---

# SwiftUI Liquid Glass

Check the build SDK and deployment target. Run the existing navigation,
bars, sheets and buttons first. System controls can pick up the new design
without extra modifiers. Remove custom fills that obscure that treatment.
Keep content, focus indicators and labels readable.

Prefer native button styles. With a compatible SDK and an iOS 15 or
macOS 12 minimum, preserve the action across both branches.

```swift
@ViewBuilder
func confirmButton(_ confirm: @escaping () -> Void) -> some View {
    if #available(iOS 26, macOS 26, *) {
        Button("Confirm", action: confirm).buttonStyle(.glassProminent)
    } else {
        Button("Confirm", action: confirm).buttonStyle(.borderedProminent)
    }
}
```

For custom floating controls, see [shape, grouping and transitions](../../shared/swiftui/liquid-glass.md).

- On iPhone and iPad, test compact and wide layouts, large text, keyboard
  presentation and VoiceOver focus. Keep actions reachable as bars minimize.
  For an extra row above scrolling content, consider `safeAreaBar(edge:)`
  on iOS 26+ or a safe area inset with a background on earlier systems.
- On Mac, check sidebars, inspectors, search scope and toolbar overflow in
  a narrow window. Use native toolbar items and `ToolbarSpacer` for groups.
  Exercise pointer and keyboard actions with the target window focused.
  Inspect contrast in both active and inactive windows.

Compare [rendered previews](../../shared/xcode-runtime.md#preview) using
the same background and destination. Use the running app for motion,
focus, scrolling and material changes behind a moving control.

Check busy backgrounds, Reduce Transparency and Reduce Motion. Report
which OS versions, appearance settings and fallback actions you verified.
