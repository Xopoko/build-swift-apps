# Development routes

Read the selected sibling skill for work beyond the direct commands.

## Swift and UI

- App languages, translation coverage, bundle fallback and RTL: `swift-localization`.
  Handle a [single catalog string](../../../shared/xcode-mcp.md#documentation-and-app-localization)
  directly. For store listings and product names use the store routes.
- Create an app project, edit targets, switch to JSON or retire a generator:
  `xcode-project-editor`. For a screen in an existing app use the UI skills below.
- Read-only Xcode security settings audit: `xcode-project-auditor`.
  To change hardening settings or adopt C bounds safety in an app target
  use `xcode-project-editor`.
- Toolchain mismatch, Swift version upgrade or language mode: `swift-migration`.
- Actor isolation, Sendable, cancellation or races: `swift-concurrency`.
- Unit tests, XCTest migration, selected cases or [Xcode results and attachments](../../../shared/build-evidence.md#result-bundles):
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

- Physical iPhone or iPad selection, Device Interaction eligibility,
  connection, Developer Mode status, install, logs or launch: `ios-device-debugger`.
- Use `iphone-developer-settings` first for iPhone system test controls,
  UI automation permission, Metal overlays, forced background termination,
  network conditioning, Universal Links or App Clip diagnostics, widget
  limits and sandbox account selection. For a live iPhone app or game test,
  follow that guide for `--recover` or a targeted `--temporary` wrapper
  before each run.
  Keep app-owned UI tests with `xcode-ui-test-stabilizer` and Simulator
  settings with `ios-simulator-debugger`.
- DerivedData, Xcode build locks, parallel jobs and disk use: `xcode-build-resources`.
  Handle a product comparison directly. For a possibly stale app [verify the product](../../../shared/verify-product.md).
- Compare device performance, frame pacing, power or GPU traces:
  `apple-performance-benchmark`.
- iOS Simulator build, launch, logs, settings, recording or UI inspection: `ios-simulator-debugger`.
  SwiftUI previews or a browser mirror: `ios-simulator-browser`.
  For live taps, typing, scrolling or hierarchy inspection use the
  [Apple device-interaction workflow](../../../shared/xcode-runtime.md#device-input)
  from the simulator debugger. Keep an installed app's state intact.
- Mac launch, helpers, Login Items, permissions, linked libraries or crashes: `macos-runtime-debugger`.
  Swift package build, run or scratch contention: `macos-swiftpm-runner`.
  Failed, flaky or missing Mac tests: `macos-test-diagnoser`. Log instrumentation: `macos-telemetry-probe`.
- SwiftUI hitches or excessive updates: `swiftui-performance-inspector`.
  CPU sampling or call trees with xctrace: use the platform debugger above.
  Explicit ETTrace profiles: `ios-ettrace-profiler`. iOS leaks: `ios-memgraph-inspector`.

## Other workflows

- Preserve [CLI exit status](../../../shared/build-evidence.md#one-command).
  Check visible changes by [replaying the interaction](../../../shared/swiftui/verification.md).
- For SSH builds, checkout drift or quoting on another host use
  `remote-mac-runner`. Skip this on the build Mac.
- Community articles and tutorials: `apple-dev-research`.
