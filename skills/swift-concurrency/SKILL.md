---
name: swift-concurrency
description: Fix actor isolation, Sendable and sending diagnostics, data races, reentrancy, task cancellation or Swift 6 concurrency migrations.
---

# Swift concurrency

Start with the exact compiler notes or a failing interleaving. Find the
mutable value, its owner and the closure, actor hop or suspension involved.
Check [the affected target's settings](../../shared/swift-toolchain.md).
An app, its tests and its packages can each use a different isolation model.

In Xcode, use [file diagnostics and build notes](../../shared/xcode-mcp.md#build-and-diagnostics)
to follow a transfer from its source to the later use. Rebuild consumers.
For a runtime race, reproduce the interleaving with a focused test.

## Diagnose the boundary

- **Migration.** Work one module at a time. In Swift 5 mode, enable complete
  checking to surface warnings before switching modes. Swift 6 mode enforces
  complete checking. Rebuild consumers when a public signature changes.
- **Runtime isolation failure.** If a Swift 6 client builds but traps
  when a [legacy callback](references/legacy-callbacks.md) fires, inspect
  the delivery executor and the isolation inferred at registration.
- **Sending risks a data race.** Check aliases, captures and later uses.
  Share a Sendable snapshot, keep mutation with one synchronized owner or
  transfer a disconnected value using `sending` if the sender can give it up.
  A `let` binding to a mutable reference still aliases it. In a `@Sendable`
  closure, audit every capture. Weak capture changes lifetime and leaves
  isolation requirements intact.
- **Isolation mismatch or a busy UI actor.** Inspect the caller, callee and
  protocol requirements. An `await` may resume on the same actor. Check
  [isolation and execution settings](references/isolation.md) before adding
  `@MainActor`, `nonisolated` or `@concurrent`. The same guide covers
  concurrent first-use crashes in type metadata.
- **Stale results.** Actor state can change across suspension. Recheck
  cancellation and request identity before publishing success or failure.
  In SwiftUI, bind the [task lifetime](../../shared/swiftui/async-state.md)
  to the view and its inputs when appropriate.
- **Leaks or cancellation.** Use `async let` or a group for scoped work.
  Give unstructured tasks an owner, teardown and error path. For callbacks,
  coordinate cancellation with registration and resume exactly once.
  Keep locks out of suspended work and callbacks. See [async cleanup](references/cleanup.md)
  for Swift 6.4 and compatibility paths.

Treat `@unchecked Sendable`, `nonisolated(unsafe)` and `@preconcurrency` as
claims needing specific justification. Preserve the target's checking level
and deployment floor. Rebuild with the original flags. Exercise an older
request completing last or cancellation during registration with controlled
inputs. Report the ownership change, verification and untested paths.

[Swift migration guide](https://www.swift.org/migration/documentation/swift-6-concurrency-migration-guide/)

## Actor-backed persistence

Isolate the authoritative cache and mutation ordering in one owner.
Build the proposed value separately. Publish it only after durable commit
or model pending state and rollback explicitly. Atomic file replacement
protects one file from partial writes. It cannot order concurrent tasks,
serialize app extensions or roll back several files.

If writing can suspend, serialize writes through one writer or use
versioned storage with conflict detection. A generation check after an
await can protect UI state while an older disk write still wins. Keep
blocking I/O off the UI actor. Test cancellation before and after commit,
disk failure, corrupt input and concurrent writes by reopening the store.
Preserve unreadable data for recovery.
