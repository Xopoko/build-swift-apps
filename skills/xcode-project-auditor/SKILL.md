---
name: xcode-project-auditor
description: Audit Xcode build settings, schemes, target dependencies and scripts for avoidable build work.
---

# Xcode Project Auditor

Trace a measured delay to the project, target or scheme that owns it.
Preserve [language mode and isolation settings](../../shared/swift-toolchain.md)
when comparing build performance across Swift 6 toolchains.

## Review

- scheme build order and target dependencies
- Debug vs Release performance settings from `../../shared/build-optimization/references/build-settings-best-practices.md`
- run script inputs/outputs, `.xcfilelist`, dependency analysis, and timestamp-changing tools
- DerivedData churn, custom steps, fixed no-op rebuild overhead, codesign, validation, CopySwiftLibs
- parallelization opportunities, explicit module settings, module maps, `DEFINES_MODULE`, and self-contained headers
- `Planning Swift module`, asset catalog compilation, and `ExtractAppIntentsMetadata` timing
- Dependency managers and generated projects. Find the owning manifest
  and measure integration overhead before recommending migration.
- Xcode 16.4+ Task Backtraces for tasks that rerun unexpectedly

When a finding depends on a setting, check the effective value for the affected target, configuration, and destination with `xcodebuild -showBuildSettings`. Read the project or xcconfig to locate its source before proposing an edit.

## Typical Wins

Skip debug-time scripts that only matter in release, add script guards and dependency metadata, remove accidental serial bottlenecks, align settings that create extra module variants, stop formatters/linters from touching unchanged files, split huge asset catalogs into resource bundles, and use Task Backtraces to find the input that triggers invalidation.

## Output

For each issue include evidence, scope, whether it affects clean/incremental/both, estimated impact, and approval requirement. If evidence points to package graph or build plugins, read and hand off to `swiftpm-build-inspector`.

## Resources

- `references/project-audit-checks.md`
- `../../shared/build-optimization/references/build-settings-best-practices.md`
- `../../shared/build-optimization/references/recommendation-format.md`
- `../../shared/build-optimization/references/build-optimization-sources.md`
