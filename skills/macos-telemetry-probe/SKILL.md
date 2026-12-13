---
name: macos-telemetry-probe
description: Instrument macOS actions with Logger or signposts and verify the corresponding unified log events.
---

# macOS telemetry

For existing logs or a crash investigation use [runtime debugging](../macos-runtime-debugger/SKILL.md).
For new instrumentation, choose one observable action, reuse the app's
subsystem and give it a stable category. Keep paths, personal data,
credentials and document contents out of logs.

This example wraps a synchronous import on macOS 12+. Use the same
signpost ID for the start and end of an interval, including on failure.

```swift
import OSLog

private let logger = Logger(subsystem: "com.example.app", category: "Import")
private let signposter = OSSignposter(logger: logger)

func measureImport<T>(_ work: () throws -> T) rethrows -> T {
    let interval = signposter.beginInterval("Import", id: signposter.makeSignpostID())
    defer { signposter.endInterval("Import", interval) }
    let result = try work()
    logger.info("Import completed")
    return result
}
```

For asynchronous work keep the interval open through completion or
cancellation. Use a separate ID per overlapping operation. For a single
event without a duration, use the logger alone.

For an [Xcode launch](../../shared/xcode-runtime.md#launch-and-debugger)
use `GetConsoleOutput` with its launch reference, `outputType` set to
`oslog` and `includeMetadata` enabled. Check subsystem and category.
For an independent stream start this before triggering the action.

```bash
/usr/bin/log stream --level info --style compact \
  --predicate 'subsystem == "com.example.app" && category == "Import"'
```

Verify the completion event on success and its absence on failure.
Inspect the interval in Instruments when timing is in scope. Report
what was observed and remove temporary probes after diagnosis.
