# Changelog

## 0.6.0

- Add Swift 6 migration guidance through 6.4.3 and a toolchain probe
  for PATH, Xcode and SwiftPM target settings. Route 63 specialists.
- Cover default actor isolation, upcoming features and async cleanup.
  Use Swift 6.3 C exports in preview reloads with an older compiler fallback.
- Update Swift Build profiling and package workflows. Account for multiple
  test products, cancelled tests and XCTest interoperability warnings.

## 0.5.0

- Apply HarnessMM guarded decision reuse to SwiftPM focus and suite runs
  and Xcode testing with result bundle verification. Store exact commands
  and results in a private trace. Stop on inconclusive evidence.
- Recognize skipped tests, split Xcode build markers and empty filters.
  Add native Swift fixtures and optional offline replay against Microsoft's
  reference controller.

## 0.4.0

- Add Swift concurrency and Swift Testing workflows. Route 62 specialists
  through one entry point with separate build and release guides.
- Ship portable Agent Plugins manifests and a local Codex marketplace.
  Synchronize compatibility manifests from the root metadata and skill tree.
- Switch to MobileBuildMCP 2.7.1 with native command fallbacks. Configure
  hosted documentation search and the Xcode bridge separately if needed.
- Preserve build and test diagnostics in local logs with bounded JSON output.
  Support standalone Swift packages in Xcode benchmarks and compile profiles.
- Update SwiftUI, App Intents, window, icon and Simulator examples.
  Type-check selected examples against Apple SDKs in the macOS test suite.
- Separate App Store checks from live actions. Compare archive and IPA
  declarations. Export options now default to Apple Distribution, support
  per-target profiles and refuse to overwrite an existing plist.
- Update Screenshot Studio to sharp 0.35.6 and pin serve-sim to 0.1.50.
  See [host requirements](docs/INSTALL.md) before updating.

## 0.3.15

- Package 61 Swift and Apple-platform skills for Codex, Claude Code, Cursor,
  pi, and manual installations.
- Cover Xcode builds, SwiftUI and AppKit, simulator debugging, profiling,
  signing and notarization, and App Store Connect workflows.
- Share common build-performance tooling and remove redundant workflow
  templates and audit scripts.
- Report failures in Xcode benchmarks and App Store preflight checks, and
  check that expected exports are created.
- Add package checks for macOS, Linux, and Windows, contribution and security
  guidance, and issue and pull request templates.
