# Commands and the focused window

Attach `.commands` to a scene. Use `CommandMenu` for a new menu or
`CommandGroup` to change a specific system group. Check placement
availability for iPadOS before sharing macOS menu code.

Publish the current window's editor with `focusedSceneValue`. Use a
view-level `focusedValue` instead for a command that should disappear or
disable when keyboard focus leaves that control.

```swift
import SwiftUI

@MainActor @Observable
final class Editor {
  struct Note: Identifiable {
    let id = UUID()
    var title = "Untitled"
  }
  var notes: [Note] = []
}

struct EditorRoot: View {
  @State private var editor = Editor()

  var body: some View {
    List(editor.notes) { note in Text(note.title) }
      .focusedSceneValue(editor)
  }
}

struct NoteCommands: Commands {
  @FocusedValue(Editor.self) private var editor: Editor?

  var body: some Commands {
    CommandGroup(after: .newItem) {
      Button("New Note") { editor?.notes.append(Editor.Note()) }
        .keyboardShortcut("n", modifiers: [.command, .option])
        .disabled(editor == nil)
    }
  }
}

@main
struct NotesApp: App {
  var body: some Scene {
    WindowGroup { EditorRoot() }
      .commands { NoteCommands() }
  }
}
```

This example uses typed focus with macOS 15+ or iPadOS 18+. Create two
notes with the same title, open another window and use the shortcut there.
Verify that each insertion affects only its window. Check disabled behavior
in a scene without an editor and provide a touch path on iPad. For AppKit
menu validation see [the responder chain](../../macos-appkit-bridge/references/responder-menus.md).
