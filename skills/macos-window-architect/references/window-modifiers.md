# SwiftUI window modifiers on macOS 15+

These fragments use application view and model types. Check API availability
against the project SDK and deployment target.

- Hide the visible title while preserving a logical title.
  ```swift
  WindowGroup("Library") {
    CatalogView()
      .toolbar(removing: .title)
      .toolbarBackgroundVisibility(.hidden, for: .windowToolbar)
  }
  ```
- Opt out of restoration for an About window.
  ```swift
  Window("About", id: "about") {
    AboutView()
      .toolbar(removing: .title)
      .toolbarBackgroundVisibility(.hidden, for: .windowToolbar)
      .containerBackground(.thickMaterial, for: .window)
      .windowMinimizeBehavior(.disabled)
  }
  .restorationBehavior(.disabled)
  ```
- Size a window to fit the visible display. Adapt the limits to its minimum usable size.
  ```swift
  WindowGroup("Player", for: Video.self) { $video in
    PlayerView(video: video)
  }
  .defaultWindowPlacement { content, context in
    let ideal = content.sizeThatFits(.unspecified)
    let visible = context.defaultDisplay.visibleRect
    return WindowPlacement(size: CGSize(width: min(ideal.width, visible.width),
                                         height: min(ideal.height, visible.height)))
  }
  .windowIdealPlacement { _, context in
    WindowPlacement(size: context.defaultDisplay.visibleRect.size)
  }
  ```
- Add a drag region outside the controls.
  ```swift
  Color.clear
    .frame(height: 48)
    .contentShape(Rectangle())
    .gesture(WindowDragGesture())
    .allowsWindowActivationEvents(true)
  ```
- Present a borderless welcome window. Provide move and close actions inside it.
  ```swift
  Window("Welcome", id: "welcome") { WelcomeView() }
    .windowStyle(.plain)
    .defaultLaunchBehavior(.presented)
  ```
