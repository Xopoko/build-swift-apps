---
name: macos-liquid-glass-designer
description: Review or adopt macOS 26+ SwiftUI Liquid Glass in sidebars, toolbars, search, sheets and floating controls.
---

# macOS Liquid Glass Designer

Check the installed SDK, minimum macOS and the existing desktop scene.
Inspect a running app bundle with the window active and inactive.

- Start with system sidebars, sheets, inspectors and toolbars. Remove fills
  that interfere with system material where appropriate. Preserve intentional
  opaque content, contrast and focus indications.
- Place search at the scope it filters. Use native toolbar items and
  `ToolbarSpacer` to distinguish groups. Check overflow at narrow widths.
- For custom actions prefer `.buttonStyle(.glass)` or `.glassProminent`.
  Gate new symbols on macOS 26+ when supporting older systems and keep
  standard controls available there. For custom grouping and morphing see
  [Liquid Glass patterns](../../shared/swiftui/liquid-glass.md).

Build and exercise resize, keyboard focus and pointer actions. Check text
over varied backgrounds and Reduce Transparency. Report the observed
result and any fallback or accessibility settings left untested.
