# Capture or inspect a stall

Reuse a matching trace. Otherwise record one repeatable action with the
SwiftUI template and Time Profiler on a representative optimized build.
Keep recordings local. Match data size, warm or cold state, device and
inspection range when comparing runs.

For a freeze, check the main thread during the unresponsive interval.

- **Busy:** inspect sampled stacks and self time. Correlate with view
  updates, decoding or other work on the main actor.
- **Blocked:** sparse CPU samples can hide a wait. Inspect thread states,
  locks, synchronous I/O and the task or thread needed for progress.

For [CLI analysis](../../../shared/cpu-profiling.md) verify the recording
includes the required instruments. A scroll hitch calls for [frame and
update evidence](understanding-improving-swiftui-performance.md).
Use hardware for device timing claims.
