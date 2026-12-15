---
name: swift-migration
description: Upgrade Swift toolchains or language modes, migrate packages and Xcode targets to Swift 6, or diagnose compiler, SDK and CI version mismatches.
---

# Swift migration

Determine whether the requested change is a compiler update, a language
mode migration, a new manifest API or adoption of a particular feature.
Start with [target evidence](../../shared/swift-toolchain.md) from both
the working and failing environments. For a compiler-only update keep the
mode, deployment target, package pins and feature settings fixed first.

When comparing [Xcode targets](../../shared/xcode-mcp.md#files-and-settings),
inspect `SWIFT_VERSION`, strict concurrency, default isolation and enabled
features per target. A language mode alone cannot identify the compiler.

1. Reproduce the baseline with the project's build and test commands.
   Identify the oldest supported compiler and OS, generated source of truth
   and affected products. Include tests, extensions, plugins and macro hosts.
2. Choose a leaf module with useful tests. For a mode migration, address
   complete concurrency diagnostics in Swift 5 mode before switching it
   to 6. Use `swift-concurrency` for ownership or actor boundary errors.
   Exercise [legacy callbacks](../swift-concurrency/references/legacy-callbacks.md)
   on their real delivery queues even when the client compiles cleanly.
3. Apply the smallest relevant [version-specific change](references/versions.md).
   Rebuild dependents. For a Swift package check [library compatibility](../swiftpm-build-inspector/references/spm-analysis-checks.md#check-library-source-compatibility)
   with an unchanged consumer.
   Keep the package tools floor when existing clients still need it.
4. Verify the supported compiler range, including the oldest configuration
   still claimed. Check release builds for optimizer-only failures. Report
   compiler builds, per-target modes, changed defaults, tests and gaps.

For a new standalone Swift 6 package, choose the lowest tools version that
supports the requested manifest APIs. Follow the repository's Xcode or Tuist
settings for generated projects. Keep machine-wide Xcode selection unchanged
when a per-command toolchain selection suffices.
