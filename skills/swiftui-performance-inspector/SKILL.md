---
name: swiftui-performance-inspector
description: Diagnose SwiftUI hitches, excessive view updates, layout churn or hangs from code and Instruments traces.
---

# SwiftUI Performance Inspector

Match one interaction, build, device, data set and time range. For
[source review](references/code-smells.md) label suspected costs as
hypotheses. For a shipping regression start with [field reports](../appstore-crash-insights/SKILL.md#xcode-field-reports).

Reuse an existing recording. For a stall or missing evidence see
[hangs and capture](references/profiling-intake.md). For CLI analysis
use the [trace workflow](../../shared/cpu-profiling.md). For update counts or frame drops
inspect [SwiftUI tracks](references/understanding-improving-swiftui-performance.md)
alongside Time Profiler.

Distinguish a single expensive body from frequent short updates, layout
or platform view work. Match the proposed change to the measured cause.
Repeat the same action and report the view, interval, metric, units,
evidence and remaining uncertainty.
