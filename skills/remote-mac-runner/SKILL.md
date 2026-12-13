---
name: remote-mac-runner
description: Run SwiftPM or Xcode from Windows or Linux over configured SSH, verify a Mac checkout, and diagnose stale files, remote paths or PowerShell quoting.
---

# Remote Mac Runner

Use this when the editor and Apple tools run on different machines. If the
agent already runs in the Mac checkout, work there directly. Keep a working
remote MCP connection for Simulator actions. Match the
[workspace path](../../shared/xcode-mcp.md#workspace) on that host.
A local Xcode session cannot verify another Mac's checkout. Never infer an SSH host from
old logs or change credentials, trust settings or the global Xcode selection.

## Establish the build inputs

1. Confirm which copy owns the edits, the Mac working directory and the
   project's build entry point. Check the revision and local changes in
   each Git checkout. Include new, renamed, deleted and generated inputs.
   A matching commit alone can miss all four.
2. Use the existing project sync procedure when authorized. Preserve changes
   on both sides. If the destination is uncertain, use a separate working
   copy. Avoid overwriting a dirty tree, mirroring with deletion or uploading
   secrets, signing material, caches and build outputs.
3. Keep the Mac scheme, SDK, configuration and destination. Use the actual
   [toolchain](../../shared/swift-toolchain.md) in the noninteractive session.
   Serialize builds sharing a scratch directory or use separate paths.

## Run one bounded job

The optional [client](scripts/remote_mac.py) needs an [existing SSH setup](../../docs/INSTALL.md#execution-host).
Run it from the local project directory with a configured host alias and a
Mac path. These PowerShell examples assume `PLUGIN_ROOT` points to the local
plugin. Substitute the actual values. On Bash use `python3` and the same
arguments. Put `--dry-run` before `--` to preview locally without a connection.

```powershell
$runner = Join-Path $env:PLUGIN_ROOT 'skills/remote-mac-runner/scripts/remote_mac.py'
$target = @('--host', 'build-mac', '--cwd', '~/Projects/Store App')
$inputs = @('--check', 'Package.swift', '--check', 'Sources/Store/Cart.swift')
py -3 $runner @target @inputs
py -3 $runner @target @inputs -- swift build --product Store
```

Omit the command to check only. A build checks the same inputs again
in its own session. Repeat `--check` for selected relative files and use
`--absent` for old paths after a rename or deletion. Use forward slashes.
SHA-256 compares exact bytes, including line endings. Only listed files are
checked. A count of zero verifies the working directory alone. The helper
never syncs project files. Check target membership if a new file is present
but still missing from the build.

For an already selected [test plan](../../shared/test-plans.md), use one
of these forms with the corresponding project and inputs.

```powershell
py -3 $runner @target @inputs --plan -- swiftpm --focus 'CartTests/testTotal' --suite 'CartTests'
py -3 $runner @target --check 'Store/Cart.swift' --plan -- xcode --workspace 'Store App.xcworkspace' --scheme 'Store App' --destination 'platform=macOS' --only 'StoreTests/CartTests/testTotal'
```

For a single Xcode build, put `xcodebuild` and the project's arguments after
`--`. An explicit `--developer-dir` before `--` applies only to this job.
Pass literal arguments. The helper uses stdin for its request and runs
without an interactive shell. Keep pipelines, secrets, prompts and commands
that read stdin out of the argument list. Use the existing transport directly
for live streams, UI control and interactive debugging.

## Interpret the response

- `ready` covers the directory and selected inputs. On `blocked` inspect
  the paths and compare both copies before retrying.
- Read the [build summary](../../shared/build-evidence.md) or test counts.
  The log or trace path belongs to the Mac. Quote only redacted diagnostics.
  A nonzero child exit is preserved. Inconclusive evidence returns 3 even
  when the tool exited zero.
- For `transport-error`, inspect SSH stderr and remote Python availability.
  If contact was lost, check for a still-running job and its result before
  retrying. Poll an existing tool session through completion. Reading the
  last lines of a log cannot establish the build exit code.
- For UI work, verify the [running build and interaction](../../shared/swiftui/verification.md)
  on the same Mac and destination. Report any limit on GUI access.
