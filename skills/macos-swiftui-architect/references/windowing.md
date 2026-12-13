# Windowing

## Intent

Use this when choosing the top-level scene model for a native macOS app.

## Choose the scene type deliberately

- Use `WindowGroup` for any scene that can have multiple independent instances.
- Use `Window` for a single unique window. Keep scene IDs unique across the app. Check [menu bar launch behavior](menu-bar-extra.md) separately from window count.
- Use `Settings` for preferences. Do not bury settings inside the main content flow.
- Use `DocumentGroup` when the app is fundamentally document-driven.

## Example: main app plus utility window

This snippet shows scene wiring only. In a real non-trivial app, keep the
`@main` app in `App/<AppName>App.swift` and put `LibraryRootView`,
`InspectorRootView`, and `SettingsView` in dedicated `Views/` files.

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
