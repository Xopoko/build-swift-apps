# Xcode Build Benchmark Artifacts

Use the same project/workspace, scheme, configuration, destination, Xcode version, and build inputs for before/after measurements. Record the benchmark command, including any `DEVELOPER_DIR` override and extra arguments.

The benchmark helper records three phases in a JSON artifact with adjacent raw logs:

- `clean` runs `xcodebuild clean` before each timed build. This clears build products. The compilation cache may still be warm.
- `incremental` starts from the last successful clean build. In this array, `build_type: "zero-change"` measures a rebuild without source edits, and `"incremental"` measures a rebuild after touching the file supplied with `--touch-file`. Run the helper with each input separately when comparing both workflows.
- `cached_clean` uses temporary DerivedData and a separate temporary compilation cache when resolved settings report caching enabled. The helper warms that cache with an untimed build, then clears its DerivedData before each timed run. Inspect cache-hit messages to establish how much was reused. Pass `--no-cached-clean` to omit this phase.

Check the return status and run counts before using an artifact. Failures exit nonzero, and recorded runs and logs can still explain what happened. A phase with zero successful runs has no meaningful median. Compare wall-clock medians and spread across equivalent phases.

The `timing_summary_categories` represent cumulative task times from Xcode's Build Timing Summary. Xcode runs tasks in parallel. Use the build timeline when you need to know which tasks delayed completion.

Benchmark schema 1.4 and diagnostic schema 1.2 include `swift_driver_settings`
when a build ran. Each sample records up to 32 distinct combinations of
observed Swift module, target triple, language mode, isolation, concurrency,
upcoming features and explicit module flag. Different settings can explain
duplicate work. Confirm the full invocation before changing a target.
The helper inspects driver lines up to 262144 characters, retains up to
32 upcoming features per variant and leaves response files unexpanded.
Missing fields mean unobserved, including for no-op builds.

See the [JSON schema](../schemas/build-benchmark.schema.json).

For a standalone package, use `--package` in its root. Xcode infers the
container from that directory. Check for competing project files first.
Record `Package.resolved`, [toolchain](../../swift-toolchain.md), scheme and destination for comparisons.
Inspect `preparation_failure` and its log if a preparation step failed.
Keep raw logs and machine-specific artifact fields local.

## Compare artifacts

Run from the plugin root. Use two completed schema 1.4 benchmarks with
explicit destinations and equivalent cache preparation.

```bash
python3 shared/build-optimization/scripts/compare_builds.py "$BEFORE" "$AFTER"
```

Save the Markdown privately or add `--json`. Exit 2 means invalid or
incomparable samples. The helper recalculates medians and ranges from raw
durations and checks phase types, command options, touch input, host,
working directory, OS and Xcode. Dedicated DerivedData paths can differ.
Review the source diff, dependency pins, cache hits, machine load and actual
compiled files separately. Matching fields cannot establish identical
conditions. Missing timing rows limit attribution. Overlapping ranges or
few samples warrant repetition before claiming a speedup. Report the
change, observed effect by phase and one competing explanation.
