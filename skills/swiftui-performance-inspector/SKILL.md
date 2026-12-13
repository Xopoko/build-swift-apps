---
name: swiftui-performance-inspector
description: Diagnose SwiftUI hitches, excessive view updates, layout churn or hangs from code and Instruments traces.
---

# SwiftUI Performance Inspector

Anchor analysis to a reproducible interaction, dataset, build and device.
Use existing traces first. For source review, identify an expensive path
or broad dependency and explain how to test the hypothesis. A code smell
alone cannot establish runtime impact.

For a shipping hang use [Xcode field diagnostics](../appstore-crash-insights/SKILL.md#xcode-field-reports)
to locate affected versions and stacks. Reproduce locally and measure
with Instruments. Preview latency is a separate workload.

| Evidence in the affected interval | Next check |
| --- | --- |
| Long view body | Match Time Profiler samples to formatting, decoding, sorting or other work |
| Many short updates | Inspect causes, observation scope, changing row IDs and feedback from geometry |
| Long platform or other updates | Inspect representable updates, text measurement and layout |
| Hang or hitch with little SwiftUI activity | Inspect main-thread stacks, waits and competing work |

For recording or reading traces consult [Apple's xctrace skill](../../shared/apple-skills.md)
when installed. Match the trace to the interaction, PID, device and time window.
Use [capture guidance](references/profiling-intake.md) for missing evidence,
[Instruments lanes](references/understanding-improving-swiftui-performance.md)
for interpretation, [hangs](references/understanding-hangs-in-your-app.md) for
stalls or [code patterns](references/code-smells.md) for a targeted change.

Compare the same interaction before and after the fix. Report the affected
view, time range, metric and units, evidence location and remaining uncertainty.
When profiling is unavailable, state what the source establishes and which
measurement would distinguish competing explanations.
