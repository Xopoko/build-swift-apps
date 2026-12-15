# Windowing

## Intent

Use this when choosing the top-level scene model for a native macOS app.

## Choose the scene type deliberately

- Use `WindowGroup` for any scene that can have multiple independent instances.
- Use `Window` for a single unique window. Keep scene IDs unique across the app. Check [menu bar launch behavior](menu-bar-extra.md) separately from window count.
- Use `Settings` for preferences. Do not bury settings inside the main content flow.
- Use `DocumentGroup` when the app is fundamentally document-driven.

## Document edits and Save As

- Edit a known value in one document. Invoke Undo and Redo in its window,
  check the value after each action and verify another document is unchanged.
  Check autosave by reopening without a manual save. SwiftUI's
  [Document](https://developer.apple.com/documentation/swiftui/updating-your-document-based-app)
  needs undo registration for autosave. Value-type `FileDocument` edits
  through the document binding already participate in undo.
- For relative links, use Save As in a different folder. Preserve the
  format's rules for rebasing external references or copying bundled assets.
  With a URL-based [reader or writer](https://developer.apple.com/documentation/swiftui/urldocumentconfiguration),
  use the operation's URL for I/O. The open document's URL may differ.
  Close and reopen both files. Verify the linked content in each and
  confirm a subsequent edit to the copy leaves the original intact.

## Example: main app plus utility window

Supply the app's own root views. A standalone inspector window needs a
defined source for its selection. For controls tied to one document, see
[inline inspectors](split-inspectors.md).

```swift
@main
struct SampleApp: App {
  var body: some Scene {
    WindowGroup("Library", id: "library") {
      LibraryRootView()
    }

    Window("Inspector", id: "inspector") {
      InspectorRootView()
    }

    Settings {
      SettingsView()
    }
  }
}
```

## Opening windows

- Use `openWindow(id:)` when a command, toolbar item, or button should open another scene.
- Keep per-window state in the scene or `@SceneStorage`, not in a single global pile.

## Pitfalls

- Avoid modeling every feature as a pushed destination inside one window.
- Exercise launch with and without restorable windows. A successful reopen from a menu action only verifies that action.
- Avoid singleton state for window-specific selections or drafts.
- If you need lower-level titlebar, tabbing, or window lifecycle control, switch to `macos-appkit-bridge`.
