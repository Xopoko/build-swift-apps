---
name: xcode-build-tuner
description: Implement selected Xcode build optimizations and compare repeat timings against the baseline.
---

# Xcode Build Tuner

Use the requested optimization and [matching baseline](../xcode-build-baseline/SKILL.md).
If the baseline is missing, measure the original first. Keep other edits
intact and isolate changes whose effects need separate attribution.

For a native target-wide edit use [Xcode MCP settings](../../shared/xcode-mcp.md#files-and-settings)
after measuring the override. Reserve `UpdateFileCompilerFlags` for a
proven per-file requirement. Check the original flags and preserve them.
Swift compilation can ignore per-file flags.

- **Settings.** Check effective values per target, destination and
  configuration with `xcodebuild -showBuildSettings`. Test a proposed override
  for that invocation before editing the owning xcconfig, manifest or project.
  See [settings and tradeoffs](../../shared/build-optimization/references/build-settings-best-practices.md).
- **Scripts.** Declare real inputs and outputs, use file lists where useful,
  and avoid rewriting unchanged files. Prove a true input change still runs
  the phase and a no-op rebuild skips it.
- **Source.** Simplify measured type-check hotspots. Preserve overload
  selection, semantics and public API. See [fix patterns](references/fix-patterns.md).
- **Packages.** Trace downstream rebuilds and verify module or dependency
  changes against consumers. Preserve intentional pins and review lockfile diffs.

An override supplied through `--extra-arg` changes the recorded command.
The [comparison helper](../../shared/build-optimization/references/benchmark-artifacts.md#compare-artifacts)
rejects that pair. For this experiment compare matching phases manually
and record the override. After applying the change to the owning file,
build and test the affected targets on the Mac. Repeat the original
benchmark without the temporary override and compare the saved samples.
Report medians and spread, absolute and
relative changes, tradeoffs across build types and artifact paths. Call out
noise, regressions and any change that only reduced parallel workload.
