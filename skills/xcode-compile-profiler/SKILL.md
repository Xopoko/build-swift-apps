---
name: xcode-compile-profiler
description: Trace slow Swift compilation, type checking and module emission to specific files and expressions.
---

# Xcode Compile Profiler

Use when compile time, type checking, or mixed-language compilation is the bottleneck. Recommend first; do not edit source or build settings without explicit approval.

## Rules

- Start from `.build-benchmark/` artifacts or raw build timing output.
- Prefer ad hoc diagnostic flags over persistent project edits.
- Rank by expected wall-clock impact, not cumulative parallel compiler work.
- If compile work is parallelized, label improvements as "Reduces compiler workload (parallel)" unless wait time should drop.
- Separate code-level, project-level, and module-level recommendations.

## Inspect

- clean and incremental `Build Timing Summary`
- long `CompileSwiftSources`, per-file compile tasks, `SwiftEmitModule`, and `Planning Swift module`
- mixed Swift/Objective-C boundaries, bridging headers, generated Swift-to-ObjC surfaces
- diagnostics:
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

Investigate the code and modules the diagnostics identify. Try explicit types or simpler expressions for measured type-check hot spots. Check imports, bridging headers, and module options when the timing points to dependency or module work.

## Output

For each recommendation include evidence, file/module, expected wait-time impact or parallel-work caveat, confidence, and whether approval is needed. If evidence points to project configuration, read and hand off to `xcode-project-auditor`.

## Resources

- `references/code-compilation-checks.md`
- `../../shared/build-optimization/references/recommendation-format.md`
- `../../shared/build-optimization/references/build-optimization-sources.md`
