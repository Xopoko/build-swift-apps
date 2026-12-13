# Custom SwiftUI Liquid Glass

Use a compatible SDK and iOS or macOS 26+ at runtime. Start with standard
controls. Reserve custom effects for a floating control layer that needs a
specific shape or transition. Leave document and list content legible.

## Shape and action

Set size, padding and foreground appearance before `glassEffect`. The
default shape is a capsule. For example, a floating status indicator
can use a rounded rectangle.

```swift
Label("Connected", systemImage: "checkmark")
  .padding()
  .glassEffect(.regular, in: .rect(cornerRadius: 16))
```

Prefer a native glass button style for buttons. `.interactive()` adds visual
feedback to a custom control. The control still needs a real action,
keyboard or assistive activation, and a label. Reserve tint for emphasis.

## Grouping and morphing

Use one `GlassEffectContainer` for nearby custom shapes that should interact.
Larger container spacing lets shapes merge from farther apart. Compare
it with the actual layout spacing. Use `glassEffectUnion(id:namespace:)`
for a shared glass region. Use a stable `glassEffectID` per effect and a
local namespace for animated insertion and removal.

```swift
@available(iOS 26, macOS 26, *)
struct ToolPalette: View {
  @Environment(\.accessibilityReduceMotion) private var reduceMotion
  @Namespace private var group
  @State private var expanded = false
  let erase: () -> Void

  var body: some View {
    GlassEffectContainer(spacing: 12) {
      HStack(spacing: 16) {
        Button(expanded ? "Hide Tools" : "Show Tools") {
          withAnimation(reduceMotion ? nil : .default) { expanded.toggle() }
        }
        .buttonStyle(.glass)
        .glassEffectID("toggle", in: group)

        if expanded {
          Button("Erase", action: erase)
            .buttonStyle(.glass)
            .glassEffectID("erase", in: group)
        }
      }
    }
  }
}
```

Check grouping with motion reduced, large labels and light or dark content
under the controls. Avoid stacking multiple effects on the same button.
For media that should visually continue behind a sidebar, try
`backgroundExtensionEffect()` on the media and keep interactive overlays
outside the extended layer.

See [custom glass views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views)
and [SwiftUI updates](https://developer.apple.com/documentation/updates/swiftui).
