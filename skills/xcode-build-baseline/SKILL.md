---
name: xcode-build-baseline
description: Benchmark clean, cached, no-change and incremental Xcode builds or compare saved measurements.
---

# Xcode Build Baseline

On the build Mac use the actual project entry point, scheme, configuration,
destination, runtime, [toolchain](../../shared/swift-toolchain.md) and
cache settings. For an original `swift build` regression, [measure the CLI](../swiftpm-build-inspector/references/spm-analysis-checks.md).
An Xcode scheme exercises a different workflow.

If the baseline is for an IDE workflow, record the
[active scheme and destination](../../shared/xcode-mcp.md#workspace)
before measuring. Avoid a warm-up `BuildProject` before a cold sample.

For existing before and after JSON inputs, [generate a comparison](../../shared/build-optimization/references/benchmark-artifacts.md#compare-artifacts)
first. Do not start a build for a report-only request.

## Measure

From the app repository set `PLUGIN_ROOT` to this plugin's directory and
`OUTPUT` to a private benchmark directory outside the source tree. The
helper invokes `xcodebuild clean`. Keep DerivedData dedicated to this
benchmark and check any project overrides for shared output paths first.

```bash
python3 "$PLUGIN_ROOT/shared/build-optimization/scripts/benchmark_builds.py" \
  --workspace "$WORKSPACE" --scheme "$SCHEME" --configuration Debug \
  --destination "$DESTINATION" --derived-data-path "$OUTPUT/DerivedData" \
  --output-dir "$OUTPUT"
```

Set `DESTINATION` to a compatible target such as `platform=macOS` or
`platform=iOS Simulator,id=$UDID`. Substitute `--project App.xcodeproj`
for a project or `--package` from a standalone package root with a scheme
from `xcodebuild -list`.

- By default the helper validates once, times three clean and three
  zero-change builds, then tests a separate warmed compilation cache
  when enabled. A clean build can still hit a warm cache.
- To test source invalidation, rerun with `--touch-file path/to/File.swift`.
  Check the actual compile tasks. Content-based checks can ignore the
  timestamp. For an edit-build loop, measure a representative content
  change separately and preserve any existing edits.
- If measuring manually, include `-showBuildTimingSummary` and record
  elapsed time separately from cumulative task times.

## Interpret

Check exit status, completed runs and [artifact fields](../../shared/build-optimization/references/benchmark-artifacts.md).
Report medians, spread, cache evidence and environment per comparable
phase. Keep raw logs private. For requested optimizations, use the
[build strategy](../xcode-build-strategist/SKILL.md) with the measured data.
