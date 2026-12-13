---
name: build-swift-apps
description: Develop and ship Swift apps. Use for Swift 6 upgrades, concurrency, tests, SwiftUI, AppKit, iOS Simulator, macOS, Xcode, SwiftPM, Tuist or App Store Connect.
---

# Build Swift Apps

Choose by the requested result. Read the matching sibling skill's `SKILL.md`
from the parent skills directory, even if the host lists only this router. Open another
only for a distinct step. Handle ordinary edits or explanations directly.
Skip unrelated tasks. For official API questions check the target SDK and
Apple or Swift documentation directly.

Follow the project's build entry point, deployment target and Swift mode.
Run Apple tools on the project's Mac or configured remote host. For bundled
helpers, `PLUGIN_ROOT` is two directories above this file's directory.
Preserve scope across handoffs. A plan, audit or dry run authorizes no live
changes. Report what actually ran, the result and any unverified behavior.

## Swift and UI

- Toolchain mismatch, Swift version upgrade or language mode: `swift-migration`.
- Actor isolation, Sendable, cancellation or races: `swift-concurrency`.
- Unit tests and XCTest migration: `swift-testing`. UI automation: `xcode-ui-test-stabilizer`.
- Screens and scenes: `ios-swiftui-architect` or `macos-swiftui-architect`.
  Split views without changing behavior: `swiftui-view-architect` or `macos-view-architect`.
- Window lifecycle: `macos-window-architect`. AppKit interop: `macos-appkit-bridge`.
- Glass: `ios-liquid-glass-designer` or `macos-liquid-glass-designer`.
  Shortcuts: `ios-intents-architect`. App icons: `app-icon-studio`.

## Run and diagnose

- iOS build, launch, logs or UI inspection: `ios-simulator-debugger`.
  Interactive mirror or package previews: `ios-simulator-browser`.
  RocketSim commands: `ios-rocketsim-operator`.
- Mac app: `macos-runtime-debugger`. Package executable: `macos-swiftpm-runner`.
  Failed, flaky or missing Mac tests: `macos-test-diagnoser`. Log instrumentation: `macos-telemetry-probe`.
- SwiftUI updates: `swiftui-performance-inspector`. iOS CPU trace:
  `ios-ettrace-profiler`. Leaks and retain cycles: `ios-memgraph-inspector`.

## Specialized tasks

- [Build speed and Tuist](references/builds.md)
- [Signing, distribution, TestFlight, store listings and Apple Ads](references/release.md)
- Community articles: `apple-dev-research`. Firmware, dyld and Mach-O: `apple-firmware-inspector`.
