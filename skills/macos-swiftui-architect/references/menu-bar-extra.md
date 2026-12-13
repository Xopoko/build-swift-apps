# Menu bar extras

Use `MenuBarExtra` for status and quick actions. Decide separately whether
the product has a Dock icon, whether its main window appears at launch and
whether more than one such window can exist.

## One window plus a menu bar entry

```swift
import SwiftUI

@main
struct DashboardApp: App {
  var body: some Scene {
    Window("Dashboard", id: "dashboard") {
      Text("Dashboard")
    }

    MenuBarExtra("Dashboard", systemImage: "bolt.circle") {
      DashboardMenu()
    }
  }
}

struct DashboardMenu: View {
  @Environment(\.openWindow) private var openWindow

  var body: some View {
    Button("Open Dashboard") { openWindow(id: "dashboard") }
    Divider()
    Button("Quit") { NSApplication.shared.terminate(nil) }
  }
}
```

- [Window](https://developer.apple.com/documentation/swiftui/window) reuses the
  existing window for the same ID. Use `WindowGroup` for independent instances.
  On macOS 15+ check `defaultLaunchBehavior` if startup behavior needs customization.
- Check the built bundle's `LSUIElement` and existing activation policy before
  changing Dock behavior. Let AppKit handle normal activation. If an explicit
  user action requires activation, investigate `NSApp.activate()` on macOS 14+.
  Avoid forcing focus on every launch.
- Keep menu labels short and localizable. For a larger interaction, use the
  window style or open a dedicated window. Keep Quit reachable in a menu-only app.

Test a cold launch, closing the last window, reopening from the menu bar
twice and quitting. Check the Dock icon and focused window at each step.
