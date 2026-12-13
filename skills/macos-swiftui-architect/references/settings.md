# macOS preferences

Declare a `Settings` scene alongside the app's primary scene. Use
`@AppStorage` for lightweight preferences shared across windows. Use a
separate draft when Cancel must discard edits.

```swift
import SwiftUI

struct Preferences: View {
  @AppStorage("showSidebarIcons") private var showIcons = true

  var body: some View {
    Form {
      Toggle("Show Sidebar Icons", isOn: $showIcons)
    }
    .formStyle(.grouped)
    .frame(minWidth: 360, minHeight: 140)
  }
}
```

Add `Settings { Preferences() }` to the app's scenes. Use `SettingsLink`
or the `openSettings` environment action on macOS 14+ for another entry
point. For multiple settings groups use `TabView` with `Tab` on macOS 15+
or preserve `.tabItem` for older deployments.

Check the Settings menu and Command-comma shortcut. Change a preference
and verify all open windows respond, then relaunch to check persistence.
