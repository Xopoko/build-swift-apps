---
name: ios-liquid-glass-designer
description: Adopt or review SwiftUI Liquid Glass on iOS and iPadOS 26+, including custom controls and earlier OS fallbacks.
---

# iOS Liquid Glass Designer

Inspect the target SDK and deployment minimum. Run the existing layout with
native navigation, tabs, sheets and buttons before adding effects. Keep
content readable behind these surfaces. Remove redundant custom fills only
where they obscure the intended system treatment.

Use a native button style for an action. Preserve its label and behavior in
the fallback. This example assumes a compatible SDK and iOS 15+ minimum.

```swift
if #available(iOS 26, *) {
  Button("Confirm", action: confirm).buttonStyle(.glassProminent)
} else {
  Button("Confirm", action: confirm).buttonStyle(.borderedProminent)
}
```

For custom floating controls, see [shape, grouping and transitions](references/liquid-glass.md).
Check a busy scrolling background, increased text size, Reduce Transparency
and Reduce Motion. Exercise the same action on the fallback OS when supported.
Report what you inspected visually, which interactions worked and any gaps.
