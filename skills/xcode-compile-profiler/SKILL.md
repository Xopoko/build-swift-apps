---
name: xcode-compile-profiler
description: Trace slow Swift compilation, type checking and module emission to specific files and expressions, separate primary from cascading compiler errors, and reduce compiler crashes.
---

# Xcode Compile Profiler

Reproduce the slow build with the same [toolchain and target settings](../../shared/swift-toolchain.md).
Check clean and incremental timings for `SwiftCompile`, `SwiftEmitModule`,
`SwiftDriver`, dependency scans and planning. Use the build timeline to
locate work delaying completion. Cumulative task times can overlap.

For a matching IDE build, narrow [`GetBuildLog`](../../shared/xcode-mcp.md#build-and-diagnostics)
by file glob or compiler task. Verify the actual frontend invocation
before attributing a delay to flags or a particular expression.

For a failed build, find the [primary error](references/compiler-failures.md#find-the-primary-error)
before reading later errors. For a signal, stack dump or `failed to produce
diagnostic`, [classify and reduce the crash](references/compiler-failures.md#reduce-a-crash).
For Xcode-side build resource problems use [Xcode build resources](../xcode-build-resources/SKILL.md).

## Instrument a separate build

On the Mac, set `PLUGIN_ROOT` to the installed plugin directory and
`OUTPUT` to a private diagnostic directory outside the source tree. The
helper cleans build products by default. Keep diagnostic DerivedData
separate from baseline builds. Use the actual project, `--workspace` or
`--package` from a standalone package root. Set `DESTINATION` to the same
destination as the baseline.

```bash
python3 "$PLUGIN_ROOT/shared/build-optimization/scripts/diagnose_compilation.py" \
  --project App.xcodeproj --scheme "$SCHEME" --configuration Debug \
  --destination "$DESTINATION" --derived-data-path "$OUTPUT/DiagnosticData" \
  --threshold 100 --output-dir "$OUTPUT"
```

Check the active frontend with `xcrun swiftc -frontend -help-hidden`.
Verify that long-expression and function-body warnings reached the target
and that a compile ran. For detailed statistics use `--stats-output` and
inspect the files in `stats_dir`. For per-function timings on a reduced
case use `-Xfrontend -debug-time-function-bodies`. Keep diagnostic flags
out of project settings.

For a SwiftPM CLI regression use the [matching CLI flags](references/code-compilation-checks.md)
on the original command. Check [toolchain sources](../../shared/build-optimization/references/build-optimization-sources.md)
for changes to module planning or compilation.

## Interpret the evidence

Compare `swift_driver_settings` in the [artifacts](../../shared/build-optimization/references/benchmark-artifacts.md)
for target, language mode or isolation differences. Check diagnostic
`severity` since a warning promoted to an error can stop compilation.
Preserve warning policy and label partial results.

Report the file or module, timing evidence and confidence. Avoid adding
an expression's time to its enclosing function's duration. Verify any
speedup on the original uninstrumented build. For settings or script
delays [trace the owning project](../xcode-project-auditor/SKILL.md).
