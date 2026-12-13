# Focus handling and field chaining

## Intent

Use `@FocusState` to control keyboard focus, chain fields, and coordinate focus across complex forms.

## Core patterns

- Use an enum to represent a fixed set of fields.
- On iOS 17+ use [defaultFocus](https://developer.apple.com/documentation/swiftui/view/defaultfocus(_:_:priority:)) for an initial preference. Avoid resetting a user choice on every appearance.
- Use `.onSubmit` to move focus to the next field.
- For dynamic fields, bind focus to stable record IDs.

## Single field on iOS 17+

```swift
struct AddServerView: View {
  @State private var server = ""
  @FocusState private var isServerFieldFocused: Bool

  var body: some View {
    Form {
      TextField("Server", text: $server)
        .focused($isServerFieldFocused)
    }
    .defaultFocus($isServerFieldFocused, true)
  }
}
```

## Field chain on iOS 17+

```swift
struct EditTagView: View {
  enum FocusField { case title, symbol }
  @State private var title = ""
  @State private var symbol = ""
  @FocusState private var focusedField: FocusField?

  var body: some View {
    Form {
      TextField("Title", text: $title)
        .focused($focusedField, equals: .title)
        .onSubmit { focusedField = .symbol }

      TextField("Symbol", text: $symbol)
        .focused($focusedField, equals: .symbol)
        .onSubmit { focusedField = nil }
    }
    .defaultFocus($focusedField, .title)
  }
}
```

## Dynamic fields on iOS 17+

```swift
struct PollView: View {
  struct Option: Identifiable {
    let id = UUID()
    var text = ""
  }

  @FocusState private var focused: Option.ID?
  @State private var options = [Option(), Option()]

  var body: some View {
    ForEach($options) { $option in
      TextField("Option", text: $option.text)
        .focused($focused, equals: option.id)
        .onSubmit {
          guard let index = options.firstIndex(where: { $0.id == option.id }) else { return }
          if index + 1 == options.count { options.append(Option()) }
          focused = options[index + 1].id
        }
    }
    .defaultFocus($focused, options.first?.id)
  }
}
```

## Design choices to keep

- Keep focus state local to the view that owns the fields.
- Use focus changes to drive UX (validation messages, helper UI).
- Pair with `.scrollDismissesKeyboard(...)` when using ScrollView/Form.

## Pitfalls

- Don’t store focus state in shared objects; it is view-local.
- If the destination is created asynchronously, request focus when that field appears. Avoid arbitrary timer delays.
