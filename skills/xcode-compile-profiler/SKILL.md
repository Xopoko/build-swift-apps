---
name: xcode-compile-profiler
description: Trace slow Swift compilation, type checking and module emission to specific files and expressions.
---

# Xcode Compile Profiler

Reproduce the slow build with the same [toolchain and target settings](../../shared/swift-toolchain.md).
Compare `swift_driver_settings` in the benchmark and diagnostic artifacts when
language mode, actor isolation or the target triple could change the result.

## Rules

- Start from `.build-benchmark/` artifacts or raw build timing output.
- Prefer ad hoc diagnostic flags over persistent project edits.
- Rank by expected wall-clock impact. Parallel work can shrink without changing the critical path.
- Separate code-level, project-level, and module-level recommendations.

## Inspect

- clean and incremental `Build Timing Summary`
- long `CompileSwiftSources`, per-file compile tasks, `SwiftEmitModule`, and `Planning Swift module`
- mixed Swift/Objective-C boundaries, bridging headers, generated Swift-to-ObjC surfaces

Check diagnostic options with `swiftc -help-hidden` and `swiftc -frontend -help-hidden`.
Verify that diagnostic flags reach the intended target in the log.

- `-Xfrontend -warn-long-expression-type-checking=<ms>`
- `-Xfrontend -warn-long-function-bodies=<ms>`
- `-Xfrontend -debug-time-function-bodies`
- `-driver-time-compilation` for Swift driver job timing
- `-Xfrontend -stats-output-dir -Xfrontend <path>`

On the Mac, set `PLUGIN_ROOT` to the installed plugin directory. Resolve
`UDID` for Simulator or use `platform=macOS`. Supply the actual project,
`--workspace`, or `--package` from a standalone package root. The helper
cleans products by default. Keep diagnostic builds isolated.

```bash
python3 "$PLUGIN_ROOT/shared/build-optimization/scripts/diagnose_compilation.py" \
  --project App.xcodeproj \
  --scheme MyApp \
  --configuration Debug \
  --destination "platform=iOS Simulator,id=$UDID" \
  --derived-data-path "$PWD/.build-benchmark/DiagnosticData" \
  --threshold 100 \
  --output-dir .build-benchmark
```

## Checks

Keep an instrumented build separate from the benchmark. A timing warning
promoted to an error can fail the build. Inspect `severity` in the artifact's
`warnings` array and treat failed runs as partial. Preserve warning policy.
For a SwiftPM-only regression, profile the failing `swift build` command
with the [matching CLI flags](references/code-compilation-checks.md).

## Output

For each recommendation include evidence, file/module, expected wait-time impact or parallel-work caveat, confidence, and whether approval is needed. If evidence points to project configuration, read and hand off to `xcode-project-auditor`.

## Resources

- `references/code-compilation-checks.md`
- `../../shared/build-optimization/references/recommendation-format.md`
- `../../shared/build-optimization/references/build-optimization-sources.md`
