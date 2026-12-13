# Interpret SwiftUI tracks

Set the inspection range around the reported interaction and align the
[SwiftUI tracks](https://developer.apple.com/documentation/xcode/understanding-and-improving-swiftui-performance)
with Time Profiler. Compare equivalent intervals.

| Signal | What to check |
| --- | --- |
| Long View Body Updates | Filter the call tree to that body. Attribute formatting, decoding and sorting before moving work. |
| Long Update Groups with short bodies | Count updates per action. Use Show Causes where available to trace broad observation, unstable IDs or geometry feedback. |
| Long Platform View Updates | Check representable updates and AppKit or UIKit layout work. |
| Other Long Updates | Inspect text measurement, geometry and layout passes. |
| Hitches with little SwiftUI activity | Correlate missed frames with main-thread stacks and rendering. |

Repeat a short spike to collect samples. After a focused change compare
update counts, body duration or missed frames for the same action.
