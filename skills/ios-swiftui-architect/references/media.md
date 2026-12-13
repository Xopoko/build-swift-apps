# Thumbnails and file previews

Reuse the project's image pipeline for caching and downsampling. For a
small remote thumbnail, SwiftUI's `AsyncImage` exposes separate loading,
success and failure phases. Supply a valid thumbnail URL. A nil URL can
leave the placeholder visible indefinitely.

This iOS 15+ example previews an already available local file. Keep the
file accessible until dismissal. For remote originals handle download,
cancellation and failure before assigning the local URL.

```swift
import SwiftUI
import QuickLook

struct AttachmentPreview: View {
  let thumbnail: URL
  let file: URL
  let title: String
  @State private var preview: URL?

  var body: some View {
    Button { preview = file } label: {
      AsyncImage(url: thumbnail) { phase in
        switch phase {
        case .empty: ProgressView()
        case .success(let image): image.resizable().scaledToFit()
        case .failure: Image(systemName: "doc")
        @unknown default: Image(systemName: "doc")
        }
      }
      .frame(width: 100, height: 100)
    }
    .accessibilityLabel(Text(title))
    .quickLookPreview($preview)
  }
}
```

[Quick Look](https://developer.apple.com/documentation/swiftui/view/quicklookpreview(_:))
clears the binding when dismissed. In a scrolling collection, put that
binding and modifier on a stable ancestor if the row can disappear. Keep
the selection per window. Verify a missing file, unavailable thumbnail,
VoiceOver activation and opening a second item after dismissal.
