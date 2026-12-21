---
name: xcode-build-resources
description: Inspect DerivedData and SwiftPM scratch paths, disk space and active users, then serialize or isolate concurrent local xcodebuild and swift runs.
---

# Xcode Build Resources

Use this when parallel agents, scripts or terminals may share a DerivedData
or SwiftPM scratch directory, or when a build fails with a locked build
database, a SwiftPM "Another instance" wait or low disk space. Run on the
build Mac. Prefer the project's own runner and keep its arguments. The
[helper](scripts/build_resources.py) needs Python 3.9+ on macOS or Linux.
It never deletes an existing path.

## Inspect

Set `PLUGIN_ROOT` to this plugin's root and pass the real command after `--`.

```bash
helper="$PLUGIN_ROOT/skills/xcode-build-resources/scripts/build_resources.py"
python3 "$helper" inspect --usage -- xcodebuild -workspace App.xcworkspace -scheme App test
python3 "$helper" inspect --path "$SCRATCH" -- swift build
```

The JSON lists each path with its source, free and used bytes, lock state,
reuse and build processes. Without a command it shows Xcode's DerivedData root.

- Explicit `-derivedDataPath`, `-clonedSourcePackagesDirPath`, absolute
  `SYMROOT`-style overrides, `--scratch-path` and `SWIFTPM_BUILD_DIR`
  (which wins in SwiftPM) are `certain`. Otherwise SwiftPM uses `.build` at
  the nearest `Package.swift`.
- Xcode's own location is inferred from preferences, workspace settings and
  the project folder's `info.plist`. If no folder matches, the whole root is
  used and marked uncertain. Project settings and `.xcconfig` files can move
  outputs. For a definite answer save `xcodebuild ... -showBuildSettings -json`
  and pass it with `--settings`. That query can resolve packages.
- `usage` is bounded by `--usage-seconds`. APFS clones may count twice.

## Run

```bash
python3 "$helper" run --wait 300 -- xcodebuild -scheme App -derivedDataPath "$DD" test
python3 "$helper" run --path "$DD" -- ./scripts/test.sh
python3 "$helper" run --isolated -- swift test --filter CartTests
```

`run` takes an exclusive lock on each path and shared locks on its parents,
so the same, nested and parent paths wait for each other. Waits end after
`--wait` seconds. The command runs without a shell. Its exit status is
returned unchanged. Signals return 128 plus the number. A final JSON line on
stderr reports `status`, `exit`, `reuse` and any blocker. Exit 75 with
`started: false` means `busy`, `outside-user` or `low-space` (`--min-free-gib`).

- The command inherits the lock. If the wrapper dies, an orphaned
  `xcodebuild` keeps it until it exits. Runners that close inherited
  descriptors lose this. Their orphaned build tools are still detected
  as processes.
- Reuse a project's existing path to keep incremental state. `reuse` compares
  the project and toolchain of the last run (`same`, `changed`, `unrecorded`).
  When a project offers a pool of directories, inspect each with the actual
  command and settings. Prefer an existing, free `same` path with no other
  writers. Confirm the configuration and destination separately. Recheck
  under `run` and wait for the preferred path or isolate after a toolchain
  change. Follow the project's own coordination policy when available.
- `--isolated` adds a fresh `-derivedDataPath` or `--scratch-path` in a new
  temporary directory, or replaces `{isolated}` in runner arguments. It
  refuses explicit locations. After the command and its descendants finish
  it removes only that directory. If one still runs after `--cleanup-grace`,
  the directory stays and `inspect` lists it. Put result bundles elsewhere.
  Package caches remain shared. Check `cleanup` and `free_delta_bytes` in
  the final report. This measures the volume's change in free space during
  cleanup, including unrelated disk activity. It can be negative. Never
  delete another run's directory based on a free lock alone.

## Limits

- Locks only coordinate runs through this helper and the same lock
  directory (`--lock-dir` or `BUILD_RESOURCES_LOCK_DIR`). Timeouts must be
  finite and at least 0. Wrap one layer only, because a nested helper on
  the same path waits for its parent.
- Other builds come from a snapshot of your own processes. Other users'
  processes are not observed. An unreadable build tool is reported as
  uncertain. A build tool with open files or
  arguments on the path blocks `run`, as does any process with that path's
  `build.db` open, including Xcode's build service. Other Xcode and
  SourceKit-LSP use is reported only. Use `--allow-outside` only after
  checking. Do not use `--ignore-lock` with SwiftPM.
- A daemon or background job started by the command can inherit the lock
  and hold it until that process exits. Waiters then time out and name it.
- `-resultBundlePath`, `-archivePath` and export paths are neither locked
  nor isolated. Give each run its own new path.
- `-xcconfig`, `XCODE_XCCONFIG_FILE` and project settings can move outputs
  without changing the command. Use `--settings` or `--path` for them.
- Isolation covers build outputs only. Package resolution can still update
  `Package.resolved` and checkouts in the shared source tree. Serialize
  dependency updates or use a separate working copy.
