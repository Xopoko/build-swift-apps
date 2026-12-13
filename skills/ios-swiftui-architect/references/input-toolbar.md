# Bottom input bar

Attach the composer to the scrolling surface with `safeAreaInset`. Keep
focus on the field. This iOS 16+ example assumes the caller synchronously
accepts the draft. For an asynchronous write, keep the text available on
failure and avoid clearing a newer draft on completion.

```swift
import SwiftUI

struct ConversationView<Messages: View>: View {
  @State private var draft = ""
  let send: (String) -> Void
  @ViewBuilder let messages: () -> Messages

  var body: some View {
    ScrollView {
      LazyVStack { messages() }
    }
    .safeAreaInset(edge: .bottom) {
      HStack {
        TextField("Message", text: $draft, axis: .vertical)
          .lineLimit(1...4)
        Button("Send") {
          send(draft)
          draft = ""
        }
        .disabled(draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
      }
      .padding()
      .background(.bar)
    }
    .scrollDismissesKeyboard(.interactively)
  }
}
```

Check the last row, Send button and keyboard dismissal with large text
and a multiline draft. For initial keyboard focus see [field focus](focus.md).
