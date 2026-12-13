# Forms and validation

Use `Form` and `Section` when the screen benefits from the platform's
grouping, accessibility and row behavior. Preserve the surrounding
navigation stack. A standalone sheet can provide its own.

Compute synchronous validity from the edited value. For asynchronous
validation, match the response to the current input before enabling Save.

```swift
import SwiftUI

struct RenameSheet: View {
  @Environment(\.dismiss) private var dismiss
  @State private var draft = ""
  let rename: (String) -> Void

  private var name: String {
    draft.trimmingCharacters(in: .whitespacesAndNewlines)
  }

  var body: some View {
    NavigationStack {
      Form {
        TextField("Name", text: $draft)
      }
      .navigationTitle("Rename")
      .toolbar {
        ToolbarItem(placement: .cancellationAction) {
          Button("Cancel") { dismiss() }
        }
        ToolbarItem(placement: .confirmationAction) {
          Button("Save") {
            guard !name.isEmpty else { return }
            rename(name)
            dismiss()
          }
          .disabled(name.isEmpty)
        }
      }
    }
  }
}
```

This iOS 16+ example assumes a synchronous, infallible action. For a
[fallible save](sheets.md), preserve the draft on error and prevent repeated
submission while saving. Check whitespace-only input, cancellation, keyboard
access and large text. See [field focus](focus.md) for multi-field forms.
