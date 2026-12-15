# SwiftUI performance review

Start with the affected path and the data it renders. For row identity,
view structure, environment and observation rules see the relevant
[Apple SwiftUI specialist](../../../shared/apple-skills.md). Without a
recording, describe the suspected cost and how to measure it.

| Suspected cause | What to check |
| --- | --- |
| Repeated sorting or filtering | Count work per update. Moving it into a computed property can repeat it on every access. Cache only across unchanged data and sort or filter inputs. |
| Formatting in a view body | Check formatter construction in the call tree. Try a value-style format and verify locale, unit and precision changes. |
| Main-actor image work | Find the decode or resize in the stack. Downsample to the displayed size and verify where the work runs. |
| Frequent updates across unrelated rows | Trace which observation or environment reads trigger updates. Narrow inputs and verify both an edited row and an untouched row. |
| Lost state during a refresh | Check for changing IDs and conditional replacement of a subtree. Verify [state and focus](../../../shared/swiftui/verification.md) after reordering. |
| Layout feedback | Check whether a size change writes state that triggers another layout. Publish only the value the view needs. |

For CPU work inspect the [callee's isolation](../../swift-concurrency/references/isolation.md).
An inherited main-actor task or caller-isolated async function can still
block rendering. Use `equatable()` only if equality covers every relevant
input and costs less than the work skipped.

Repeat the original action and [compare the relevant tracks](understanding-improving-swiftui-performance.md).
Check for stale results after a data or environment change.
