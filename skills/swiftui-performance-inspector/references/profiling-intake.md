# Collecting SwiftUI performance evidence

Reuse a supplied trace or local recording when it covers the reported issue.
For source-only requests, label performance predictions as hypotheses.

1. Choose one interaction, such as scrolling the same 200 rows for ten
   seconds. Record revision, device or Simulator, OS, build configuration,
   data size and whether the content was already cached.
2. On a Mac, use Product > Profile with the SwiftUI template and a
   representative optimized build. If using the command line, check available
   templates with `xcrun xctrace list templates`. Respect the project's
   capture policy and use fixture data where possible.
3. Record the action. Select a comparable inspection range including the
   trigger and inspect the SwiftUI and Time Profiler tracks together.
   A short spike may require repeated samples. For memory growth use
   Allocations or an appropriate memory graph.
4. Save the trace locally and record the time range. After a change,
   repeat under the same conditions. Compare hitch count, update count
   per action or body duration, as appropriate. Separate warm and cold runs.

Simulator results can help locate a culprit. Verify timing on representative
hardware when device performance is the question. If the necessary device
or workflow is inaccessible, request only the missing reproduction detail or
redacted excerpt that would resolve the uncertainty.

See [Apple's SwiftUI performance guide](https://developer.apple.com/documentation/xcode/understanding-and-improving-swiftui-performance)
for the timeline and inspection controls.
