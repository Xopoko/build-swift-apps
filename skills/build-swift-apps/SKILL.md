---
name: build-swift-apps
description: Create Xcode projects and ship Swift apps. Use for Swift 6 upgrades, concurrency, tests, SwiftUI, document apps, AppKit, Xcode security settings, C bounds safety, iOS Simulator, macOS, remote Mac builds, Xcode MCP, SwiftPM, Tuist, App Store Connect, App Review privacy checks, store analytics, In-App Events, StoreKit purchases or Apple Foundation Models.
---

# Build Swift Apps

Choose by the requested result. Read the matching sibling skill's `SKILL.md`
from the parent skills directory, even if the host lists only this router. Open another
only for a distinct step. Handle ordinary edits or explanations directly.
Skip unrelated work outside app development and distribution. For official
APIs use `DocumentationSearch` when available and confirm target SDK
availability. For in-app catalogs handle the edit directly using
[Apple's prerequisites](../../shared/xcode-mcp.md#documentation-and-app-localization).

For work in an Xcode project, prefer [native Xcode MCP](../../shared/xcode-mcp.md)
when connected to the correct checkout. Match the workspace by path and
reuse its identifier. Use [runtime tools](../../shared/xcode-runtime.md)
for previews, device input and debugging. Handle simple build checks and
bridge diagnosis directly. Use [setup checks](../../docs/INSTALL.md#mcp-servers)
for a connection problem. Use the existing CLI workflow for missing tools,
explicit commands, standalone packages, CI parity and release artifacts.
Avoid duplicate launches or builds. Source-only work needs no connection.

Preserve the project's entry point, deployment target, generator and Swift
mode. Use an external integration when requested or needed for a specific capability.
Run Apple tools on the project's Mac. For SSH builds from another host,
checkout drift or broken command quoting use `remote-mac-runner` first.
If already working on the Mac or a working remote MCP session, go directly
to the task. `PLUGIN_ROOT` is two directories above this file's directory.
Preserve scope across handoffs. A plan, audit or dry run authorizes no live
changes. Report what actually ran and what remains unverified. For a visible
bug [replay the failing interaction](../../shared/swiftui/verification.md) on the new build.

Consult [Apple specialists](../../shared/apple-skills.md) only for the
requested subtask. Keep reviews read-only and migrations scoped. Use
local guidance when absent. Check [setup](../../docs/INSTALL.md#apple-specialists)
only for installation or diagnosis.

## Swift and UI

- Create an app project, edit targets, switch to JSON or retire a generator:
  `xcode-project-editor`. For a screen in an existing app use the UI skills below.
- Read-only Xcode security settings audit: `xcode-project-auditor`.
  To change hardening settings or adopt C bounds safety in an app target
  use `xcode-project-editor`.
- Toolchain mismatch, Swift version upgrade or language mode: `swift-migration`.
- Actor isolation, Sendable, cancellation or races: `swift-concurrency`.
- Unit tests and XCTest migration: `swift-testing`. UI automation: `xcode-ui-test-stabilizer`.
- On-device generation, LanguageModelSession or model tools: `apple-foundation-models`.
- In-app StoreKit code, restore, entitlement bugs and local purchase tests:
  `storekit-purchases`. For product catalog changes use the store routes.
- iPhone Duo adaptation or iOS UX review: `ios-swiftui-architect`.
  Figma and SwiftUI mapping: `swiftui-view-architect`.
- Screens, scenes and SwiftUI document apps (including migration and autosave):
  `ios-swiftui-architect` or `macos-swiftui-architect` by platform.
  Refactor an existing view or Mac window root with `swiftui-view-architect`.
- Window lifecycle: `macos-window-architect`. AppKit interop: `macos-appkit-bridge`.
- Liquid Glass on iOS, iPadOS or Mac: `swiftui-liquid-glass-designer`.
  App Intents and Shortcuts: `ios-intents-architect`. App icons: `app-icon-studio`.

## Run and diagnose

- iOS build, launch, logs, Simulator settings, recording or UI inspection: `ios-simulator-debugger`.
  SwiftUI previews or a browser mirror: `ios-simulator-browser`.
  For live taps, typing, scrolling or hierarchy inspection use the
  [Apple device-interaction workflow](../../shared/xcode-runtime.md#device-input)
  from the simulator debugger. Keep an installed app's state intact.
- Mac launch, linked libraries or crashes: `macos-runtime-debugger`.
  Build or run a Swift package: `macos-swiftpm-runner`.
  Failed, flaky or missing Mac tests: `macos-test-diagnoser`. Log instrumentation: `macos-telemetry-probe`.
- SwiftUI hitches or excessive updates: `swiftui-performance-inspector`.
  CPU sampling or call trees with xctrace: use the platform debugger above.
  Explicit ETTrace profiles: `ios-ettrace-profiler`. iOS leaks: `ios-memgraph-inspector`.

## Specialized tasks

- [Build speed, Swift package inspection and Tuist](references/builds.md)
- [App Review, privacy, releases, signing, TestFlight, listings, analytics, events, Apple Ads and RevenueCat](references/release.md)
- Community articles and tutorials: `apple-dev-research`.
