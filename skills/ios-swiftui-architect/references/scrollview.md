# Scrolling and lazy stacks

Start with a [List](list.md) for row selection and standard actions.
Use a scroll view for mixed sections or horizontal strips. For small
collections, a regular stack can measure all children immediately. For
large collections use a lazy stack and keep item identities stable.

## Jump to a known item

This example uses iOS 17+ and accepts a pending ID, including one set
before data arrives. Keep the request until the target is present.
Resolve a missing or deleted ID when the owner knows loading is complete.

```swift
struct MessageList: View {
    struct Message: Identifiable {
        let id: Int
        let text: String
    }

    let messages: [Message]
    @Binding var pendingID: Int?

    private var availableID: Int? {
        guard let pendingID, messages.contains(where: { $0.id == pendingID })
        else { return nil }
        return pendingID
    }

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading) {
                    ForEach(messages) { message in
                        Text(message.text).id(message.id)
                    }
                }
            }
            .onChange(of: availableID, initial: true) { _, id in
                guard let id else { return }
                proxy.scrollTo(id, anchor: .center)
                pendingID = nil
            }
        }
    }
}
```

For paged data, resolve the destination in the data source before
scrolling. Keep the user's position when new rows arrive unless they
are following the latest item. Verify that focus and the target row
stay visible with a [composer](input-toolbar.md) and software keyboard.
For media layouts see [adaptive grids](grids.md).
