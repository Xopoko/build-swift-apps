# Matched transitions

## Intent

Use matched transitions to create smooth continuity between a source view (thumbnail, avatar) and a destination view (sheet, detail, viewer).

## Core patterns

- Use a shared `Namespace` and a stable ID for the source.
- Use `matchedTransitionSource` + `navigationTransition(.zoom(...))` on iOS 18+.
- Use `matchedGeometryEffect` for in-place transitions within a view hierarchy.
- Keep IDs stable across view updates (avoid random UUIDs).

## Example: media preview to full-screen viewer (iOS 18+)

```swift
struct MediaPreview: View {
  let attachment: MediaAttachment
  @Namespace private var namespace
  @State private var selected: MediaAttachment?

  var body: some View {
    Button { selected = attachment } label: {
      ThumbnailView(attachment: attachment)
    }
      .matchedTransitionSource(id: attachment.id, in: namespace)
      .sheet(item: $selected) { item in
        MediaViewer(item: item)
          .navigationTransition(.zoom(sourceID: item.id, in: namespace))
      }
  }
}
```

## In-place geometry changes

For a view that moves between two positions in one hierarchy, match
the outgoing and incoming views in the same animated update. Keep
one active source per ID in the namespace. Replacing only a symbol
inside a stationary image has no geometry change to animate.

```swift
struct MovingBadge: View {
    @Namespace private var group
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var pinned = false

    private var badge: some View {
        Image(systemName: "pin.fill")
            .matchedGeometryEffect(id: "pin", in: group)
    }

    var body: some View {
        Button {
            withAnimation(reduceMotion ? nil : .default) { pinned.toggle() }
        } label: {
            HStack {
                if pinned { badge }
                Text(pinned ? "Unpin" : "Pin")
                Spacer()
                if !pinned { badge }
            }
            .contentShape(Rectangle())
        }
    }
}
```

Exercise rapid reversals, dismissal after a data update and Reduce Motion.
For more on matching and source selection see
[Apple's geometry rules](https://developer.apple.com/documentation/swiftui/view/matchedgeometryeffect(id:in:properties:anchor:issource:)).
