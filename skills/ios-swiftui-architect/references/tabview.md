# Tab navigation

Use [tabs](https://developer.apple.com/design/human-interface-guidelines/tab-bars)
for independent destinations. A compose or add action belongs on a button
in the relevant toolbar. Intercepting selection to run an action can leave
the visible content out of sync with the selected tab.

On iOS 18+ pair each `Tab` with a distinct value of the selection type.
Use [the search role](https://developer.apple.com/documentation/swiftui/tabrole/search)
for a search destination. Check search presentation separately on iOS 26+.

```swift
import SwiftUI

struct LibraryTabs: View {
  enum Destination: Hashable { case books, search }
  @State private var selected: Destination = .books
  @State private var query = ""
  let titles: [String]

  var body: some View {
    TabView(selection: $selected) {
      Tab("Books", systemImage: "books.vertical", value: .books) {
        Text("Books: \(titles.count)")
      }
      Tab(value: .search, role: .search) {
        NavigationStack {
          Text("Matches: \(titles.count { $0.localizedCaseInsensitiveContains(query) })")
            .navigationTitle("Search")
        }
        .searchable(text: $query)
      }
    }
  }
}
```

The example counts a small local collection. For a remote search use
[a cancellable request](searchable.md). Preserve [per-tab navigation](navigationstack.md)
when switching tabs. For dynamic tabs, use stable record IDs and select a
remaining destination if the active tab disappears.

- On iPad check `.tabViewStyle(.sidebarAdaptable)` with `TabSection` for a
  secondary hierarchy. Confirm that destinations remain reachable at compact widths.
- For earlier systems keep `.tabItem` and `.tag` with matching selection types.
- With an iOS 27 SDK and runtime, [`.prominent`](https://developer.apple.com/documentation/swiftui/tabrole/prominent)
  can emphasize one tab on supported tab bars. It remains a destination.
