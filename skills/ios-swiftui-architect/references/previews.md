# Previews

Use the preview matching the reported state, including loading, empty
or error cases when relevant. Supply deterministic data and inject the
dependencies required by the view. Keep previews independent of live
accounts, network services and production storage.

## Example: simple preview states

```swift
#Preview("Loaded") {
  ProfileView(profile: .fixture)
}

#Preview("Empty") {
  ProfileView(profile: nil)
}
```

## Example: preview with injected dependencies

```swift
#Preview("Search") {
  SearchView()
    .environment(SearchClient.preview(results: [.fixture, .fixture2]))
    .environment(Theme.preview)
}
```

If the preview crashes, check its setup and keep required app dependencies
intact. [Render the selected variant](../../../shared/xcode-runtime.md#preview)
and check the actual content. A mock response alone may leave a search
view idle until the preview also supplies its query.
