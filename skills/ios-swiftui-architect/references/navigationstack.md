# NavigationStack and per-tab history

Use a regular destination link for local pushes. Bind a path for external
routes, state restoration, programmatic pushes or pop-to-root actions.
Store lightweight IDs and resolve current data at the destination.

## Independent stacks

This iOS 16+ example can be used once per tab. Here the parent owns each path
so a deep link can select a tab and replace only that tab's path.

```swift
enum Route: Hashable, Codable {
  case book(id: String)
  case author(id: String)
}

struct CatalogStack<Content: View>: View {
  @Binding var path: [Route]
  @ViewBuilder let content: () -> Content

  var body: some View {
    NavigationStack(path: $path) {
      content()
        .navigationDestination(for: Route.self) { route in
          switch route {
          case .book(let id): BookView(id: id)
          case .author(let id): AuthorView(id: id)
          }
        }
    }
  }
}
```

Use the application's destination views and handle inaccessible or deleted IDs.
Register destinations inside the stack, outside lazy row builders. For a
complete tab shell see [app wiring](app-wiring.md).

## Dynamic tabs

For a fixed set, give each tab a path property or let the tab root own its
own `@State`. For data-driven tabs, key paths by stable tab ID. A binding can
read the empty default without inserting anything during view evaluation.

```swift
@State private var paths: [String: [Route]] = [:]

private func path(for tabID: String) -> Binding<[Route]> {
  Binding(
    get: { paths[tabID] ?? [] },
    set: { paths[tabID] = $0 }
  )
}
```

Remove stale paths on tab deletion and clear routes that become inaccessible
on account changes. For restoration, decode defensively and validate each
destination before showing it. Check back gestures and switching tabs after
a [deep link](deeplinks.md).
