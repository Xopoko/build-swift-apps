---
name: macos-swiftpm-runner
description: Build, run or test a Package.swift library or executable on macOS and diagnose SwiftPM or Swift Build migration failures.
---

# macOS SwiftPM Runner

Identify the runnable product or test, package root and
[active toolchain](../../shared/swift-toolchain.md). Check `swift package --version`
and `swift build --help` for the selected build system. SwiftPM previewed
Swift Build in 6.3 and made it the default in 6.4. The manifest's tools
version alone cannot tell you which engine runs.

Use the project's existing invocation. Keep configuration, traits, SDK,
target triple, scratch path, lockfile and toolchain consistent. Run from
the package root or specify `--package-path` for a nested package.

- Inspect `swift package describe --type json` for products and targets.
  Use `swift package dump-package` for the evaluated manifest.
- Use `swift build --target NAME` for one target or `--product NAME` for
  a product. Locate binaries with `swift build --show-bin-path` and the
  same build options. Output paths changed with Swift Build.
- Use `swift run NAME` followed by program arguments for an executable.
  For an app with a host scheme, signing or embedded extensions, use its
  [Xcode workflow](../../shared/xcode-mcp.md#workspace). For a GUI bundle see `macos-runtime-debugger`.
- Check `swift test list`, then `swift test --filter 'Suite/testName'`.
  Swift Build can run a separate test runner per target. Verify the cases
  across all runners. Use [guarded runs](../../shared/test-plans.md) for a
  planned focus and suite when the helper preserves the required options.

For a regression, capture the first error with the original command. Use
the [engine comparison](../swiftpm-build-inspector/references/spm-analysis-checks.md)
only if needed. Keep logs local with the [summary helper](../../shared/build-evidence.md).
Report the engine, product or test scope, command and observed outcome.
