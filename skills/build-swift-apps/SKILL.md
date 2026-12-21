---
name: build-swift-apps
description: Create Xcode projects and ship Swift apps. Use for Swift 6 upgrades, concurrency, tests, SwiftUI, app localization, Instruments, iPhone debugging, DerivedData, document apps, AppKit, Xcode security settings, C bounds safety, iOS Simulator, macOS, remote Mac builds, Xcode MCP, SwiftPM, Tuist, App Store Connect, App Review privacy checks, store analytics, In-App Events, StoreKit purchases or Apple Foundation Models.
---

# Build Swift Apps

Read the matching sibling's `SKILL.md` for the current goal, even when
only this router is listed. Handle ordinary edits, explanations, simple
builds and [bridge diagnosis](../../docs/INSTALL.md#mcp-servers) directly.
Skip unrelated work. `PLUGIN_ROOT` is two levels above this file's directory.

Preserve the project's entry point, generator, deployment target and Swift
mode. Keep audits, plans and handoffs read-only. Report actual results and
gaps. For visible bugs [replay the interaction](../../shared/swiftui/verification.md)
on the changed build.

- Prefer [Xcode MCP](../../shared/xcode-mcp.md) for the matching checkout.
  Check that the executor has the tools before handing off.
  Reuse the workspace ID and [runtime session](../../shared/xcode-runtime.md).
  Avoid duplicate builds and launches. Source edits work offline.
- For APIs use `DocumentationSearch` when available and check the target SDK.
  Use [Apple specialists](../../shared/apple-skills.md) on demand,
  with local guidance when unavailable.
- Use project CLI commands for missing tools, explicit requests, standalone
  packages, CI parity and archives. Preserve exit status in [noisy logs](../../shared/build-evidence.md#one-command).
  For SSH builds, checkout drift or quoting issues from another host use
  `remote-mac-runner`. Skip that step on the Mac or a working MCP connection.

## Swift and UI

- App languages, translation coverage, bundle fallback and RTL: `swift-localization`.
  Handle a [single catalog string](../../shared/xcode-mcp.md#documentation-and-app-localization)
  directly. For store listings and product names use the store routes.
- Create an app project, edit targets, switch to JSON or retire a generator:
  `xcode-project-editor`. For a screen in an existing app use the UI skills below.
- Read-only Xcode security settings audit: `xcode-project-auditor`.
  To change hardening settings or adopt C bounds safety in an app target
  use `xcode-project-editor`.
- Toolchain mismatch, Swift version upgrade or language mode: `swift-migration`.
- Actor isolation, Sendable, cancellation or races: `swift-concurrency`.
- Unit tests, XCTest migration, selected cases or [Xcode results and attachments](../../shared/build-evidence.md#result-bundles):
  `swift-testing`. UI automation: `xcode-ui-test-stabilizer`.
- On-device generation, LanguageModelSession or model tools: `apple-foundation-models`.
- In-app StoreKit code, restore, entitlement bugs and local purchase tests:
  `storekit-purchases`. For product catalog changes use the store routes.
- iPhone Duo adaptation or iOS UX review: `ios-swiftui-architect`.
  Figma and SwiftUI mapping: `swiftui-view-architect`.
- Screens, scenes and SwiftUI document apps (including migration and autosave):
  `ios-swiftui-architect` or `macos-swiftui-architect` by platform.
  Refactor an existing view or Mac window root with `swiftui-view-architect`.
- Window lifecycle, sheet ownership or Spaces: `macos-window-architect`.
  AppKit controls, delegates and responders: `macos-appkit-bridge`.
- Liquid Glass on iOS, iPadOS or Mac: `swiftui-liquid-glass-designer`.
  App Intents and Shortcuts: `ios-intents-architect`. App icons: `app-icon-studio`.

## Run and diagnose

- Physical iPhone or iPad connection, install, logs or launch: `ios-device-debugger`.
- DerivedData, Xcode build locks, parallel jobs and disk use: `xcode-build-resources`.
  For a possibly stale app [verify the product](../../shared/verify-product.md).
- Compare device performance, frame pacing, power or GPU traces:
  `apple-performance-benchmark`.
- iOS Simulator build, launch, logs, settings, recording or UI inspection: `ios-simulator-debugger`.
  SwiftUI previews or a browser mirror: `ios-simulator-browser`.
  For live taps, typing, scrolling or hierarchy inspection use the
  [Apple device-interaction workflow](../../shared/xcode-runtime.md#device-input)
  from the simulator debugger. Keep an installed app's state intact.
- Mac launch, linked libraries or crashes: `macos-runtime-debugger`.
  Swift package build, run or scratch contention: `macos-swiftpm-runner`.
  Failed, flaky or missing Mac tests: `macos-test-diagnoser`. Log instrumentation: `macos-telemetry-probe`.
- SwiftUI hitches or excessive updates: `swiftui-performance-inspector`.
  CPU sampling or call trees with xctrace: use the platform debugger above.
  Explicit ETTrace profiles: `ios-ettrace-profiler`. iOS leaks: `ios-memgraph-inspector`.

## Specialized tasks

- [Build speed, Swift package API compatibility, dependencies and Tuist](references/builds.md)
- [App Review, privacy, releases, signing, TestFlight, listings, analytics, events, Apple Ads and RevenueCat](references/release.md)
- Community articles and tutorials: `apple-dev-research`.
