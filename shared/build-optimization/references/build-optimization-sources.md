# Build optimization references

Use the source for the affected layer. Match the toolchain version to the
project and prefer measurements from the actual invocation.

## Swift and SwiftPM

- [SwiftPM release notes at Swift 6.4.3](https://github.com/swiftlang/swift-package-manager/blob/swift-6.4.3-RELEASE/Sources/PackageManagerDocs/Documentation.docc/ReleaseNotes/6.4.md)
  cover Swift Build defaults, product paths, test runners, resource rules,
  driver integration and compatibility checks.
- [Swift 6.3](https://www.swift.org/blog/swift-6.3-released/) introduced
  Swift Build preview support and trait discovery. [Swift 6.2](https://www.swift.org/blog/swift-6.2-released/)
  added SwiftSyntax prebuilt support. [Swift 6.1](https://www.swift.org/blog/swift-6.1-released/)
  introduced package traits.
- [Swift 6.4](https://www.swift.org/blog/swift-6.4-released/) describes
  compiler, debugger and package manager changes. Check the
  [active target](../../swift-toolchain.md) for mode-specific behavior.

## Xcode

- [Incremental build performance](https://developer.apple.com/documentation/xcode/improving-the-speed-of-incremental-builds)
  covers timing summaries, target dependencies, script inputs and outputs.
- [Build efficiency in source code](https://developer.apple.com/documentation/xcode/improving-build-efficiency-with-good-coding-practices)
  covers bridging headers, imports and type inference.
- [Explicit module dependencies](https://developer.apple.com/documentation/xcode/building-your-project-with-explicit-module-dependencies)
  and [WWDC24 on explicitly built modules](https://developer.apple.com/videos/play/wwdc2024/10171/)
  explain scanning, module variants and scheduling.
- [Xcode 26 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26-release-notes)
  document compilation caching and explicit module defaults, including
  exceptions for earlier language modes and Swift/C++ interoperability.
  [Xcode 27 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-27-release-notes)
  describe dependency scanner changes. Check the
  [build settings reference](https://developer.apple.com/documentation/xcode/build-settings-reference)
  and resolved target settings before testing overrides.
