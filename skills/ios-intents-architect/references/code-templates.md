# Code templates

These snippets target an iOS 26+ app with Swift 6. Replace sample services
and records with the app's own isolated services and Sendable data. Check
target membership, actor isolation and metadata extraction in the app build.
Under Swift 6.2+ check the [default actor of each target](../../../shared/swift-toolchain.md).
Keep UI handoffs on the main actor. Send values across service boundaries.
An app extension can have a different isolation default and process lifetime.

## Open-app handoff intent

```swift
import AppIntents

struct OpenComposerIntent: AppIntent {
  static let title: LocalizedStringResource = "Open composer"
  static let description = IntentDescription("Open the app to compose content")
  static let supportedModes: IntentModes = .foreground(.immediate)

  @Parameter(
    title: "Prefilled text",
    inputConnectionBehavior: .connectToPreviousIntentResult
  )
  var text: String?

  @MainActor
  func perform() async throws -> some IntentResult {
    AppIntentRouter.shared.pending.append(.compose(text ?? ""))
    return .result()
  }
}
```

For a single-scene app running the intent in the app process, the scene can
observe this queue, handle the first route when ready, then remove it exactly
once. A real multiwindow app needs an explicit target scene. Use a durable
handoff for a separate process. See [process selection](system-surfaces.md#execution) for shared targets on iOS 27+.

```swift
import Observation

@MainActor @Observable
final class AppIntentRouter {
  enum Route {
    case compose(String)
    case section(SectionIntentValue)
  }

  static let shared = AppIntentRouter()
  var pending: [Route] = []
  private init() {}
}
```

For targets supporting earlier systems, mark the `supportedModes` property
`@available(iOS 26, *)`. Add a [compatibility declaration](https://developer.apple.com/documentation/appintents/appintent/openappwhenrun)
only for an app-process intent that must foreground on those systems.
Setting this flag to true in an app extension causes an error.

```swift
@available(*, deprecated)
extension OpenComposerIntent {
  static var openAppWhenRun: Bool { true }
}
```

## Inline action intent

```swift
import AppIntents

struct CreateItemIntent: AppIntent {
  static let title: LocalizedStringResource = "Create item"
  static let description = IntentDescription("Create a new item without opening the app")
  static let supportedModes: IntentModes = .background

  @Parameter(title: "Title")
  var title: String

  @Parameter(title: "Workspace")
  var workspace: WorkspaceEntity

  func perform() async throws -> some IntentResult & ProvidesDialog {
    try await ItemService.shared.createItem(title: title, workspaceID: workspace.id)
    return .result(dialog: "Item created.")
  }
}
```

## Fixed selection with `AppEnum`

```swift
import AppIntents

enum SectionIntentValue: String, AppEnum {
  case inbox
  case projects
  case settings

  static let typeDisplayRepresentation: TypeDisplayRepresentation = "Section"

  static var caseDisplayRepresentations: [Self: DisplayRepresentation] {
    [
      .inbox: "Inbox",
      .projects: "Projects",
      .settings: "Settings",
    ]
  }

  var toTab: AppTab {
    switch self {
    case .inbox: .inbox
    case .projects: .projects
    case .settings: .settings
    }
  }
}

struct OpenSectionIntent: AppIntent {
  static let title: LocalizedStringResource = "Open section"
  static let supportedModes: IntentModes = .foreground(.immediate)

  @Parameter(title: "Section")
  var section: SectionIntentValue

  @MainActor
  func perform() async throws -> some IntentResult {
    AppIntentRouter.shared.pending.append(.section(section))
    return .result()
  }
}
```

## Entity and query

```swift
import AppIntents

struct WorkspaceEntity: AppEntity, Identifiable {
  let workspace: Workspace

  var id: String { workspace.id }

  static let typeDisplayRepresentation: TypeDisplayRepresentation = "Workspace"
  static let defaultQuery = WorkspaceQuery()

  var displayRepresentation: DisplayRepresentation {
    DisplayRepresentation(title: "\(workspace.name)")
  }
}

struct WorkspaceQuery: EntityQuery {
  func entities(for identifiers: [WorkspaceEntity.ID]) async throws -> [WorkspaceEntity] {
    let workspaces = try await WorkspaceStore.shared.workspaces(matching: identifiers)
    return workspaces.map(WorkspaceEntity.init)
  }

  func suggestedEntities() async throws -> [WorkspaceEntity] {
    try await WorkspaceStore.shared.recentWorkspaces().map(WorkspaceEntity.init)
  }

  func defaultResult() async -> WorkspaceEntity? {
    guard let workspace = try? await WorkspaceStore.shared.currentWorkspace() else { return nil }
    return WorkspaceEntity(workspace: workspace)
  }
}
```

## Dependent query

```swift
import AppIntents

struct ProjectEntity: AppEntity, Identifiable {
  let project: Project

  var id: String { project.id }

  static let typeDisplayRepresentation: TypeDisplayRepresentation = "Project"
  static let defaultQuery = ProjectQuery()

  var displayRepresentation: DisplayRepresentation {
    DisplayRepresentation(title: "\(project.name)")
  }
}

struct ProjectSelectionIntent: WidgetConfigurationIntent {
  static let title: LocalizedStringResource = "Project widget configuration"

  @Parameter(title: "Workspace")
  var workspace: WorkspaceEntity?

  @Parameter(title: "Project")
  var project: ProjectEntity?
}

struct ProjectQuery: EntityQuery {
  @IntentParameterDependency<ProjectSelectionIntent>(\.$workspace)
  var configuration

  func entities(for identifiers: [ProjectEntity.ID]) async throws -> [ProjectEntity] {
    try await fetchProjects().filter { identifiers.contains($0.id) }.map(ProjectEntity.init)
  }

  func suggestedEntities() async throws -> [ProjectEntity] {
    try await fetchProjects().map(ProjectEntity.init)
  }

  func defaultResult() async -> ProjectEntity? {
    try? await fetchProjects().first.map(ProjectEntity.init)
  }

  private func fetchProjects() async throws -> [Project] {
    guard let workspaceID = configuration?.workspace.id else { return [] }
    return try await ProjectStore.shared.projects(in: workspaceID)
  }
}
```

## Widget configuration intent

```swift
import AppIntents
import WidgetKit

struct ActivityWidgetConfiguration: WidgetConfigurationIntent {
  static let title: LocalizedStringResource = "Activity widget configuration"
  static let description = IntentDescription("Choose which workspace and filter the widget should show")

  @Parameter(title: "Workspace")
  var workspace: WorkspaceEntity?

  @Parameter(title: "Filter")
  var filter: ActivityFilterEntity?
}
```

## App shortcuts provider

```swift
import AppIntents

struct AppShortcuts: AppShortcutsProvider {
  static var appShortcuts: [AppShortcut] {
    AppShortcut(
      intent: OpenComposerIntent(),
      phrases: [
        "Open composer in \(.applicationName)",
        "Draft with \(.applicationName)",
      ],
      shortTitle: "Open composer",
      systemImageName: "square.and.pencil"
    )

    AppShortcut(
      intent: CreateItemIntent(),
      phrases: [
        "Create item with \(.applicationName)",
        "Add a task in \(.applicationName)",
      ],
      shortTitle: "Create item",
      systemImageName: "plus.circle"
    )
  }
}
```

## Inline file input

```swift
import AppIntents
import UniformTypeIdentifiers

enum ImportFailure: Error { case empty, missingURL }

struct ImportAttachmentIntent: AppIntent {
  static let title: LocalizedStringResource = "Import attachment"
  static let supportedModes: IntentModes = .background

  @Parameter(
    title: "Files",
    supportedContentTypes: [.image, .pdf, .plainText],
    inputConnectionBehavior: .connectToPreviousIntentResult
  )
  var files: [IntentFile]

  func perform() async throws -> some IntentResult & ProvidesDialog {
    guard !files.isEmpty else { throw ImportFailure.empty }
    let urls = try files.map { file in
      guard let url = file.fileURL else { throw ImportFailure.missingURL }
      return url
    }
    for url in urls {
      let scoped = url.startAccessingSecurityScopedResource()
      defer { if scoped { url.stopAccessingSecurityScopedResource() } }
      try await AttachmentImporter.shared.importFile(at: url)
    }

    return .result(dialog: "Imported \(files.count) file(s).")
  }
}
```

The sample importer accepts file URLs only. For in-memory files, adapt the
service to consume data with a size limit. Validate contents before import
and make retries safe if a later item fails after earlier items succeeded.
