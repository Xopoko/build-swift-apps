---
name: tuist-generation-doctor
description: Diagnose Tuist generation errors and build or launch regressions in generated workspaces.
---

# Tuist Generation Doctor

Reproduce the earliest failing step with the original wrapper, pinned
Tuist and Xcode versions, focus query, cache profile and lockfiles. Save
the first relevant diagnostic before changing inputs. Stop the sequence
on failure so a stale workspace or app cannot hide it.

- **Install or manifest evaluation.** Check the owning root, helper
  imports, pinned ProjectDescription API, environment inputs and resolved
  revisions. Identify the [package integration](../tuist-workspace-navigator/SKILL.md#dependency-integration)
  before invoking `tuist install`. Review unexpected lockfile changes.
- **Generation.** Inspect target names, dependency cycles, paths and
  overlapping source, resource or buildable folder entries. If a target
  is missing, check the generation configuration and destination filter
  first. On versions with `--destination`, a simulator-only graph can differ
  from a device build even with the same query. Compare the focused graph
  with full generation under matching options. When
  binary substitution is suspect, compare the same query with
  `--cache-profile none` if [supported](https://tuist.dev/en/docs/cli/generate/run).
  Hold other inputs fixed and restore the requested profile afterwards.
- **Build or link.** Inspect the [generated workspace and selected scheme](../tuist-workspace-navigator/SKILL.md#generate-and-verify).
  After regeneration recheck [the open container](../../shared/xcode-mcp.md#workspace)
  and its targets before relying on an IDE build log.
  Trace missing products to consumer edges, custom configurations or
  plugin outputs. For duplicate symbols compare static and dynamic
  linkage across the app, frameworks and tests.
- **Launch.** Verify the actual installed product, identifier and device
  using the [Simulator workflow](../ios-simulator-debugger/SKILL.md#build-and-launch)
  or [Mac debugger](../macos-runtime-debugger/SKILL.md). Compare embedded
  frameworks, runpaths, resource bundles and entitlements with a known-good
  build. Inspect linker flags if a missing Objective-C category is implicated.

Fix the owning input and rerun through the original failure. Report the stage,
cause, command and evidence. For a suspected Tuist defect, isolate a minimal
reproduction with versions and redacted diagnostics. Keep project pins intact.
