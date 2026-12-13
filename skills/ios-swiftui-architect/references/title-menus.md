# Navigation title menu

On iOS 16+ use a title menu when the title represents the active context.
Use a normal toolbar item for actions that need to stay visible. A custom
principal item can replace the system title and its menu affordance.

```swift
struct FolderScreen: View {
    enum Folder: CaseIterable, Hashable {
        case inbox, archive

        var title: LocalizedStringKey {
            switch self {
            case .inbox: "Inbox"
            case .archive: "Archive"
            }
        }
    }

    struct Message: Identifiable {
        let id: String
        let subject: String
    }

    @State private var selection = Folder.inbox
    let messages: (Folder) -> [Message]

    var body: some View {
        List(messages(selection)) { message in
            Text(message.subject)
        }
        .navigationTitle(selection.title)
        .navigationBarTitleDisplayMode(.inline)
        .toolbarTitleMenu {
            ForEach(Folder.allCases, id: \.self) { folder in
                Button(folder.title) { selection = folder }
            }
        }
    }
}
```

Present the screen in a navigation stack. Check that the selected folder,
title and message list agree after a switch, including with large text.
