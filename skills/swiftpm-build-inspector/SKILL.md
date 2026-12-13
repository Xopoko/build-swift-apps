---
name: swiftpm-build-inspector
description: Investigate SwiftPM build overhead from package graphs, pins, plugins, macros and duplicate modules.
---

# SwiftPM Build Inspector

Gather evidence before recommending package changes. Do not edit manifests/dependencies without explicit approval.

## Inspect

- `Package.swift`, `Package.resolved`
- local vs remote packages
- build-tool/package plugins
- binary targets
- dependency layering, imports, cycles, oversized modules
- timing summaries/logs showing package work

Trace a package from the selected target to the observed build task. Use
`swift package describe --type json` for SwiftPM targets, resolved manifests
for transitive edges and project references for direct Xcode dependencies.
A checkout or pin alone does not establish a dependency of that target.

For an Xcode project, set `PLUGIN_ROOT` to this plugin directory. The helper
contacts Git remotes to check branch pins. Inspect the URLs before using it
and stay with local evidence for offline reviews.

```bash
python3 "$PLUGIN_ROOT/skills/swiftpm-build-inspector/scripts/check_spm_pins.py" --project App.xcodeproj
```

Check whether a listed tag is a compatible SwiftPM version before recommending it. A commit revision is an option when determinism is needed and no suitable version exists. A failed tag lookup leaves availability unknown. Preserve intentional branch tracking.

## Focus Areas

- graph shape and downstream rebuild scope
- plugin overhead in local/CI builds
- clean-environment checkout/fetch cost
- config drift causing duplicate module variants
- dependency direction violations and cycles; extract shared contracts into protocol/interface modules
- edits causing verified broad recompilation
- umbrella modules with `@_exported import`
- test targets depending on the app target instead of the module under test
- Swift macro or `swift-syntax` cascades
- multi-platform build multiplication (iOS/watchOS/tvOS/macOS variants)

Modular SDK migrations do not automatically speed builds. Compare `SwiftCompile`, `SwiftEmitModule`, and `ScanDependencies` task counts and benchmark before recommending for performance; note when the benefit is import hygiene/API surface rather than wait time.

If the same module appears multiple times in timing output, investigate option/variant drift before source shaving.

## Report

For each finding include evidence, affected package/plugin, clean vs incremental impact, CI impact, estimated wait-time impact, and approval requirement. If the bottleneck is not package-related, hand off to `xcode-project-auditor` or `xcode-compile-profiler`.

References:

- [SwiftPM checks](references/spm-analysis-checks.md)
- [Recommendations](../../shared/build-optimization/references/recommendation-format.md)
- [Build optimization sources](../../shared/build-optimization/references/build-optimization-sources.md)
