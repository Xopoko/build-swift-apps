# Scroll-reveal detail surfaces

For a page of primary content followed by a page of details, try a
vertical `ScrollView` with `.scrollTargetBehavior(.paging)` on iOS 17+.
Keep spacing zero and use `.containerRelativeFrame(.vertical)` for
viewport-sized pages. If text can grow beyond a page, let content flow
or use view-aligned scrolling with `.scrollTargetLayout()`.

On iOS 18+ derive the smallest useful value from scroll geometry. For
example, to show an affordance after the first page passes halfway, send
a Boolean rather than writing every pixel of movement to view state.

```swift
import SwiftUI

struct DetailPages<First: View, Second: View>: View {
  @ViewBuilder let first: () -> First
  @ViewBuilder let second: () -> Second
  @State private var pastMidpoint = false

  var body: some View {
    ScrollViewReader { proxy in
      ScrollView {
        VStack(spacing: 0) {
          first().containerRelativeFrame(.vertical).id(0)
          second().containerRelativeFrame(.vertical).id(1)
        }
      }
      .scrollTargetBehavior(.paging)
      .onScrollGeometryChange(for: Bool.self) { scroll in
        scroll.contentOffset.y + scroll.contentInsets.top > scroll.containerSize.height / 2
      } action: { _, passed in
        pastMidpoint = passed
      }
      .overlay(alignment: .bottomTrailing) {
        Button(pastMidpoint ? "Back" : "Details") {
          proxy.scrollTo(pastMidpoint ? 0 : 1, anchor: .top)
        }
        .buttonStyle(.borderedProminent)
        .padding()
      }
    }
  }
}
```

Reserve space for the button if it can cover content. For continuous
effects scope progress to the animated subtree, clamp it to 0...1 and
measure the distance between resting offsets. Gate decorative motion on
Reduce Motion. A visibility threshold can fire mid-drag. For a settled
page check the idle scroll phase and current target.

Test interruption, rotation, VoiceOver and the largest text size. Verify
that the second page and return action are reachable without a swipe.
