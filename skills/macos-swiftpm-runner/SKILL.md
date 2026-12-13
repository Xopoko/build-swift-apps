---
name: macos-swiftpm-runner
description: Build, run or test a Package.swift library or executable with SwiftPM on macOS.
---

# macOS SwiftPM Runner

Read the project's entrypoint, manifest, toolchain pin and platform
requirements. A package dependency inside an Xcode app may need the app's
scheme and resources. Use a Mac for Apple SDK targets.

Choose the command that produces the requested evidence. Run in the package
root, or use `--package-path` for a nested package.

- **Discover** products and targets with `swift package describe` when the
  manifest alone is ambiguous.
- **Build** with `swift build`, selecting `--target`, `--product` or
  `-c release` when the task depends on that scope or configuration.
- **Run** an executable with `swift run ProductName` and its arguments.
  This builds it as needed. Library-only packages need a test or a consumer.
  For a GUI bundle, use `macos-runtime-debugger`.
- **Test** with `swift test`. Discover exact names with `swift test list`,
  then narrow with `--filter 'Suite/testName'`. Verify a matching case ran.
  For a planned focus and suite, use the [guarded test helper](../../shared/test-plans.md).

For noisy builds and tests use the optional
[summary helper](../../shared/build-evidence.md). Keep dependency pins and
caches intact while diagnosing a failure. Report the product or test scope,
command and observed result, including the first dependency, compiler,
linker or runtime error if blocked.
