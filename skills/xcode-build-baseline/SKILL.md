---
name: xcode-build-baseline
description: Benchmark clean, cached, no-change and incremental Xcode builds with repeatable timing artifacts.
---

# Xcode Build Baseline

On the build Mac, set `PLUGIN_ROOT` to this plugin directory. Run from the
app repository. The helper cleans build products. Use a dedicated DerivedData
path for benchmarks so other work in the same checkout stays intact.

## Rules

- Keep workspace/project, scheme, configuration, destination, DerivedData path, and warm-up rules consistent.
- Record the [active toolchain](../../shared/swift-toolchain.md) and build settings.
  Keep Xcode and Swift fixed unless the compiler is the variable under test.
- Capture clean and incremental behavior separately.
- Write timestamped JSON artifacts under `.build-benchmark/`.
- Report medians and spread.
- For iOS Simulator set `UDID` to an available device. Record the runtime.

## Inputs

Infer or ask for workspace/project, scheme, configuration, destination, simulator/device preference, custom DerivedData needs, and a representative Swift file for incremental touch tests.

## Default Run

1. Normalize the build command and record every cache-affecting flag.
2. Run one untimed validation build, or use `--skip-warmup` if validation is already complete.
3. Run 3 clean builds.
4. Run 3 zero-change builds, or supply `--touch-file path/to/SomeFile.swift` to measure rebuilds after touching a source file. Run the helper with each input separately if you need both results.
5. If `COMPILATION_CACHE_ENABLE_CACHING = YES` is detected, run 3 cached-clean builds using temporary DerivedData. Use `--no-cached-clean` to omit that phase.
6. Preserve raw logs and the JSON artifact.

Preferred helper:

```bash
python3 "$PLUGIN_ROOT/shared/build-optimization/scripts/benchmark_builds.py" \
  --workspace App.xcworkspace \
  --scheme MyApp \
  --configuration Debug \
  --destination "platform=iOS Simulator,id=$UDID" \
  --derived-data-path "$PWD/.build-benchmark/DerivedData" \
  --output-dir .build-benchmark
```

Use `--project App.xcodeproj` instead of `--workspace` for a project. For a
standalone Swift package use `--package` from its root and a scheme reported
by `xcodebuild -list`. For macOS use `--destination "platform=macOS"`.
A touched timestamp may leave content-based inputs unchanged. Check the
actual compile tasks before claiming a source rebuild.

If the helper is unavailable, run equivalent `xcodebuild` commands with `-showBuildTimingSummary` and keep raw output.

## Output

Report medians and ranges for completed phases, dominant timing categories,
environment, artifact path and noise. Compare `swift_driver_settings` samples
for target or language-mode changes. A no-op build may have no compiler lines.

If the user only requested measurement, stop there. For optimization, hand the artifact to the relevant skill: `xcode-compile-profiler`, `xcode-project-auditor`, `swiftpm-build-inspector`, or `xcode-build-strategist`.

## Resources

- `../../shared/build-optimization/references/benchmark-artifacts.md`
- `../../shared/build-optimization/schemas/build-benchmark.schema.json`
