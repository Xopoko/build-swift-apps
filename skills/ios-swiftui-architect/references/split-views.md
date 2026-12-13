# Adaptive columns

Choose by the relationship between the panes.

- For hierarchical selection, use `NavigationSplitView` on iOS 16+. Bind list
  selection to a stable ID. A collapsed layout needs a path back to the list.
- For two related surfaces without navigation, use `ArrangementView` on
  iOS 27.1+ with a compatible SDK. Keep both pieces reachable at small sizes.
- Use a custom split for independent sizing or behavior the system cannot
  express. Derive layout from available space, including multitasking, and
  keep user choices separate from temporary size changes.

## Navigation

```swift
struct CatalogView: View {
  let books: [Book]
  @State private var selectedID: Book.ID?

  var body: some View {
    NavigationSplitView {
      List(books, selection: $selectedID) { book in
        NavigationLink(book.title, value: book.id)
      }
    } detail: {
      if let book = books.first(where: { $0.id == selectedID }) {
        BookDetail(book: book)
      } else {
        Text("Select a book")
      }
    }
  }
}
```

## Two related surfaces

```swift
struct Comparison: View {
  let original: String
  let revision: String

  var body: some View {
    if #available(iOS 27.1, *) {
      ArrangementView {
        Text(original)
      } secondary: {
        Text(revision)
      }
      .arrangementViewStyle(.split)
    } else {
      VStack(alignment: .leading) {
        Text(original)
        Text(revision)
      }
    }
  }
}
```

Check collapse, expansion, a deleted selection, larger text and narrow
window resizing. Consult [SwiftUI updates](https://developer.apple.com/documentation/updates/swiftui)
and the target SDK for availability.
