---
name: swift-concurrency
description: Fix Swift isolation and Sendable diagnostics, data races, actor reentrancy, task cancellation and Swift 6 concurrency migrations.
---

# Swift concurrency

Start with the exact compiler diagnostic and notes, or a failing interleaving.
Find the mutable value, who owns it, and which closure, actor hop or suspension
crosses the boundary. Inspect callers and protocol requirements before
changing an annotation.

## Check the affected module

Compiler version, language mode and deployment target are separate. Check
`swift --version`, the target's manifest or effective Xcode build settings,
and the actual compiler invocation when defaults differ. Look for
`-swift-version`, `-strict-concurrency`, `-default-isolation` and enabled
upcoming features. Check the manifest for grouped settings such as
`.enableUpcomingFeature("ApproachableConcurrency")` as well as individual
flags. Test and app targets may differ.

- In a migration, isolate one target at a time. In Swift 5 mode, complete
  concurrency checking can surface warnings before changing language mode.
  Preserve the requested compatibility floor and existing checking level.
- With Swift 6.2's `NonisolatedNonsendingByDefault` enabled, a nonisolated
  async function can stay on the caller's actor. An `await` alone does not
  move CPU work off the UI actor. If concurrent execution is required, check
  compiler support for `@concurrent` and what crosses the boundary.

## Choose a fix with an ownership argument

- Keep UI state on its UI actor. Send immutable Sendable values across
  boundaries or give shared mutable state one synchronized owner. Check
  aliases after a transfer. A `let` binding to a mutable reference still aliases it.
- Treat every potential suspension as a point where state can change.
  Recheck identity or generation before committing a result. Test an older
  request finishing after a newer one, including cancellation.
- Scope child work with `async let` or a task group when its lifetime belongs
  to the operation. For unstructured tasks identify the owner, teardown and
  error path. Cancellation is cooperative. A detached task loses actor context.
- Bridge callbacks with a single resume path across success, failure and
  cancellation. Account for cancellation racing registration. Avoid holding
  a lock across a suspension or invoking callbacks while locked.
- Treat `@unchecked Sendable`, `nonisolated(unsafe)` and `@preconcurrency` as
  claims needing specific justification. Do not quiet a diagnostic by
  disabling checks, changing global defaults or moving unrelated work to main.

Rebuild the original target under the same flags and exercise the disputed
ordering with controlled inputs. Report the ownership change, verification
and any remaining untested interleaving. For language details consult the
[Swift migration guide](https://www.swift.org/migration/documentation/swift-6-concurrency-migration-guide/)
and [Swift 6.2 concurrency changes](https://www.swift.org/blog/swift-6.2-released/).
