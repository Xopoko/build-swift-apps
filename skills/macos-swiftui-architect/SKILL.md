---
name: macos-swiftui-architect
description: Design macOS SwiftUI scenes, document apps, commands, settings, menu bar extras, sidebars and inspectors.
---

# macOS SwiftUI Architect

For document loading, editing, migration or autosave use [SwiftUI documents](../../shared/apple-skills.md#swiftui-documents).
For editors, check [Save As and undo](references/windowing.md#document-edits-and-save-as)
on disposable copies.
For new platform APIs or layout behavior consult the
[Apple SwiftUI specialists](../../shared/apple-skills.md). Verify
[resizing](../../shared/swiftui/adaptive.md) on the running app.

Inspect the app's scenes, deployment target and existing command handlers.
Choose the surface by how users enter it and which state it owns.

| Need | Start with |
| --- | --- |
| Independent windows, one unique window, or documents | [WindowGroup, Window or DocumentGroup](references/windowing.md) |
| Sidebar selection with persistent details or inspector | [NavigationSplitView](references/split-inspectors.md) |
| Shortcuts or contextual actions | [Commands and focus](references/commands-menus.md) |
| Preferences | [Settings](references/settings.md) |
| Status or quick actions | [MenuBarExtra](references/menu-bar-extra.md) |

Keep selection and drafts in the window root. Use `@SceneStorage` for
restorable lightweight choices and `@AppStorage` for preferences. Share
only intentionally app-wide state. See [state lifetimes](../../shared/swiftui/state-ownership.md)
and [async loading](../../shared/swiftui/async-state.md) as needed.

Keep rows scannable, let system sidebars and toolbars adapt, and expose
primary actions to both pointer and keyboard. Resolve command targets from
the focused scene. For launch or restoration defects see [window behavior](../macos-window-architect/SKILL.md).

Use a [preview](../../shared/xcode-runtime.md#preview) for layout. For
scene, menu or focus changes [launch the Mac scheme](../../shared/xcode-runtime.md#launch-and-debugger)
and exercise the command with the intended window active.

[Verify the scene](../../shared/swiftui/verification.md) at the affected
window width. Check the pointer and keyboard paths for a changed command.
For multiple windows, switch focus between different selections and verify
that only the intended window responds.
