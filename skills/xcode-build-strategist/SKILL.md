---
name: xcode-build-strategist
description: Find the main causes of slow Xcode builds and prioritize fixes by measured wall time.
---

# Xcode build strategy

Identify which wait matters to the developer. A clean CI build, branch
switch, no-op rebuild and edit-build loop exercise different work. Preserve
the actual workspace or project, scheme, configuration, destination, cache
state and toolchain used by that workflow.

For `swift build` or `swift test`, measure the original CLI workflow.
Investigate [Swift Build engine changes](../swiftpm-build-inspector/references/spm-analysis-checks.md)
when a toolchain upgrade changes the baseline.

For an IDE report correlate [`GetBuildLog`](../../shared/xcode-mcp.md#build-and-diagnostics)
with the slow build to locate candidate tasks. A single `elapsedTime`
cannot establish an improvement.

Use matching recent measurements or [collect a baseline](../xcode-build-baseline/SKILL.md)
on the build Mac. Check completion, sample count and spread. Inspect the
timeline for the work that delays completion. Cumulative task times can
exceed total elapsed time when tasks overlap.

| Evidence | Follow-up |
| --- | --- |
| Long type checks, compilation or module emission | [Profile compilation](../xcode-compile-profiler/SKILL.md) |
| Unexpected script execution, planning, signing or serial targets | [Audit project](../xcode-project-auditor/SKILL.md) |
| Repeated package builds, plugins, macros or module variants | [Inspect SwiftPM](../swiftpm-build-inspector/SKILL.md) |

For two saved samples use the [comparison report](../../shared/build-optimization/references/benchmark-artifacts.md#compare-artifacts).
Separate measured wall-time deltas from task attribution and proposed savings.

Choose the investigation supported by the evidence. Report the bottleneck,
risk, artifact path and the measurement that would disprove the proposed
fix. Label likely savings as estimates. For a review or plan, stop there.
When the user requested changes, [apply and remeasure](../xcode-build-tuner/SKILL.md)
within that scope. Preserve the baseline even when a change regresses.
