# Settings controls

Use a `Toggle` for a Boolean preference, a `Slider` for a bounded value,
and a `Picker` for a discrete choice. Match picker tags to the binding type.
Use a segmented style only if the translated labels fit at larger text sizes.

This iOS 15+ example displays the scale in the user's locale. Keep a
meaningful control label even when the value is rendered separately.

```swift
import SwiftUI

struct ScaleControl: View {
  @Binding var scale: Double

  var body: some View {
    VStack {
      Slider(value: $scale, in: 0.5...1.5, step: 0.1) {
        Text("Font size")
      }
      .accessibilityValue(Text(scale, format: .percent))
      Text(scale, format: .percent)
    }
  }
}
```

Test both limits and the VoiceOver adjustment gesture. Keep the control
bound to its actual owner so an external update is visible while editing.
