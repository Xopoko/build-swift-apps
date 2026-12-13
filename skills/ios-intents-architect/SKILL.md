---
name: ios-intents-architect
description: Expose iOS App Intents, entities and App Shortcuts to Siri, Shortcuts, Spotlight, widgets or controls.
---

# iOS Intents Architect

For execution, entity queries and discovery use the
[Apple App Intents specialist](../../shared/apple-skills.md) when installed.
For SDK 27 schemas or migration use the matching release guide. Verify
availability in the actual extension target before adopting an API.

Start from an action the user wants outside the app. Find its domain service,
target membership, deployment minimum and caller. An extension and the main
app may run in different processes.

- Use simple parameters or `AppEnum` for fixed choices. Use `AppEntity`
  with stable IDs and an `EntityQuery` for records. Resolve saved IDs against
  the active account and recheck permissions before changing data.
- On iOS 26+ set [supportedModes](https://developer.apple.com/documentation/appintents/appintent/supportedmodes).
  Choose `.background` for inline work or `.foreground(.immediate)` for a UI
  handoff. For opening an entity, check `OpenIntent`. For older targets
  see the compatibility example in [templates](references/code-templates.md).
- Reuse the app's routing and domain logic. Protect sensitive actions with
  the appropriate authentication and confirmation. Propagate failures so
  an automation cannot continue as if a write succeeded.
- Add an `AppShortcutsProvider` when discoverable phrases are needed.
  For schema or Siri-specific requests check [system surfaces](references/system-surfaces.md).
  For an intent or query shared with extensions, verify which process
  executes it. Check [execution targets](references/system-surfaces.md#execution)
  on iOS 27+ before relying on app-only state.

For Xcode projects compare host and extension with
[`XcodeListTargets`](../../shared/xcode-mcp.md#files-and-settings).
Filter `GetBuildLog` for App Intents extraction and the owning module.

Build the app and affected extensions, inspect metadata extraction diagnostics,
and invoke the action from the intended surface when available. Test an
unavailable record or denied permission. For UI handoff, check cold and warm
launch. Report what actually appeared or changed and any untested surface.
