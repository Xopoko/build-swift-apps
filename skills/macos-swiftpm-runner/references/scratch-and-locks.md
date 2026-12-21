# Scratch paths, locks and reuse

## Lock ownership

SwiftPM takes an exclusive lock on the scratch directory for the whole
command. A second command on the same path prints
`Another instance of SwiftPM (PID: N) is already running using '...'`
and waits. The PID comes from `.lock` in the scratch directory. It is
written by the holder but not removed on exit, so it can be stale.

1. Check the PID with `ps -p "$PID" -o pid,ppid,etime,command`. Confirm
   it is SwiftPM on the same package and scratch path.
2. If it is your own earlier run, wait for it to exit and check its
   status. If it belongs to the user, an IDE or CI, leave it running.
3. The message appears only while a live process holds the kernel file
   lock, which is released on exit. Deleting `.lock` does not clear it.

Avoid hidden flags such as `--ignore-lock`. Two writers can corrupt the
build. To run in parallel with an owned command, use a separate scratch path.

## Separate scratch paths

Use `--scratch-path` for a disposable diagnosis, a parallel run or an
engine comparison. Create it with `mktemp -d` outside the source tree and
remove only that directory when done. Pass the same path to every command
in the sequence, including `--show-bin-path`. A fresh path refetches
dependencies from the shared cache and rebuilds everything. Measure that
cost apart from warm builds.

`swift package clean` removes build outputs but keeps checkouts and
artifacts. `swift package reset` removes the whole scratch directory.
`swift package purge-cache` clears shared caches for all packages. Use
them only on a path you own and only when stale state is the suspect.

## Reuse binaries and tests

- Run an already built executable from `swift build --show-bin-path` with
  the same configuration, triple and scratch path. Rebuild after any
  source, manifest, trait or flag change. Check its modification time
  when in doubt.
- `swift test --skip-build` runs previously built test products. It fails
  if they are missing and does not detect stale ones. Build first with
  `swift build --build-tests` using identical options, then reuse.
- `swift run` and `swift test` rebuild by default. Prefer that for a
  final verification. Report reuse explicitly when a step skipped building.
