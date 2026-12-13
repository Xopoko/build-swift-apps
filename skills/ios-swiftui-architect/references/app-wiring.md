# App wiring and dependency lifetimes

Start with the minimum scene that represents the app. Add tabs only for
independent top-level destinations. A simple detail push needs no app router.

## Example with a shared library and separate windows

This iOS 18+ example uses a single observable library and one navigation
history per window. Each tab that needs push navigation can own its own path.
Use the existing project types for persistence and network access.

```swift
import SwiftUI

@Observable @MainActor
final class Library {
  struct Book: Identifiable {
    let id: String
    let title: String
  }

  var books: [Book] = []
}

@main
struct ReaderApp: App {
  @State private var library = Library()

  var body: some Scene {
    WindowGroup {
      ReaderRoot()
        .environment(library)
    }
  }
}

struct ReaderRoot: View {
  enum Section: Hashable { case library, reading }

  @Environment(Library.self) private var library
  @State private var section: Section = .library
  @State private var path: [Library.Book.ID] = []

  var body: some View {
    TabView(selection: $section) {
      Tab("Library", systemImage: "books.vertical", value: .library) {
        NavigationStack(path: $path) {
          List(library.books) { book in
            NavigationLink(book.title, value: book.id)
          }
          .navigationTitle("Library")
          .navigationDestination(for: Library.Book.ID.self) { id in
            if let book = library.books.first(where: { $0.id == id }) {
              Text(book.title)
            } else {
              ContentUnavailableView("Book unavailable", systemImage: "book.closed")
            }
          }
        }
      }
      Tab("Reading", systemImage: "bookmark", value: .reading) {
        Text("Reading list")
      }
    }
  }
}
```

- In features with multiple kinds of destinations use lightweight typed
  [routes](navigationstack.md). Keep [sheets](sheets.md) local unless unrelated
  screens need to present the same destination.
- Share services through explicit inputs or a scoped environment. Supply
  deterministic substitutes in previews. For SwiftData place the model
  container at the common ancestor whose descendants share that store.
- Give account-dependent loads a [task key](../../../shared/swiftui/async-state.md).
  On sign-out, cancel old work, clear account-specific navigation and
  invalidate stale results. A service can own a subscription that spans
  windows. Attaching it to every window can duplicate work.
- Exercise tab switching, back navigation and deletion of the selected record.
  Open a second scene where supported and check that its history starts independently.
