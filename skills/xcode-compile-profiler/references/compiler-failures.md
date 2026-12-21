# Failed and crashed compiles

## Find the primary error

Keep the full log from the original command. Read it in build order, not
from the end. The primary error is the first `error:` with a source
location in the earliest failing target. Wrapper lines such as
`Command SwiftCompile failed with a nonzero exit code` or
`emit-module command failed with exit code 1` only report status.

Treat these as cascading until the primary error is fixed:

- `no such module` or missing `.swiftmodule` in a target that depends on
  a target that already failed.
- Errors in the same file after an invalid declaration, a missing type or a
  failed macro expansion. Fix the first one and rebuild.
- Cancelled or skipped tasks after the first failure. Parallel builds can
  print later failures first, so compare task start order and targets.

With Xcode MCP, narrow `GetBuildLog` to errors for the failing task. Report
the primary error, its target and the command. List cascades separately.
Recheck after one fix. A clean log of one target does not verify the scheme.

## Classify a compiler crash

A signal alone does not establish a compiler defect. Check the process,
signal, memory pressure and cancellation first. A frontend stack dump
can identify the phase or declaration in the `While ...` lines.
`Failed to produce diagnostic for expression` indicates a diagnostic
failure even if the compiler exited normally. Reduce the expression
and preserve its types. Report a crash only with process evidence.

1. Record the compiler from the [toolchain checks](../../../shared/swift-toolchain.md),
   the failing frontend invocation (`-v`) and the source file.
2. Confirm a crash on a clean rebuild of the same target in a fresh
   DerivedData or scratch path. Stale module caches can crash a frontend.
3. Avoid fixed workarounds until the trigger is known. Rewriting the
   expression named in the stack is fine as a temporary change once verified.

## Reduce a crash

Work on a disposable copy. Reproduce with a single `swiftc -typecheck`,
`-emit-module` or `-c` invocation that keeps the original language mode,
upcoming features, target triple, SDK and import paths. Then delete code
in steps and keep only changes that preserve the same crash signature.
Replace dependency imports with minimal local declarations when possible.
Check that the reduced case still crashes in both Swift 5 and 6 modes
when relevant, and with the latest available release toolchain.

The driver creates a crash reproducer only with compilation caching on.
It notes `crash reproducer is created at` and uses `SWIFT_CRASH_DIAGNOSTICS_DIR`
when set. Reproducers and stack dumps contain source and paths. Keep them
private and attach only the reduced case to a report. See
[Swift bug reporting](https://www.swift.org/contributing/).
