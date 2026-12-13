---
name: tuist-migration-planner
description: Plan or implement an Xcode-to-Tuist migration and compare build, signing, test and launch behavior.
---

# Tuist Migration Planner

If the only goal is readable diffs or creating targets from a terminal,
evaluate [native project editing](../xcode-project-editor/SKILL.md) first.
Keep Tuist for requested migrations, shared Swift manifests and workflows
that depend on its generated graph.

For a plan, return the target mapping, risks and parity checks. Only
generate files for implementation. Use the project's pinned Tuist and
Xcode versions on the build Mac.

## Map the original project

For open projects, compare [Xcode workspace selections](../../shared/xcode-mcp.md#workspace)
and `XcodeListTargets` between the original and generated graphs. Keep
each workspace handle paired with its own path.

Capture the working build or first existing failure. Preserve the actual
workspace or project, shared schemes, configurations, SDK, destination and
test plans. Compare effective `xcodebuild -showBuildSettings` per target,
including deployment target, Swift mode, isolation, bundle ID, Info.plist,
signing and entitlements. Keep build artifacts separate for each graph.

Use [a distinct project name](https://tuist.dev/en/docs/guides/features/projects/adoption/migrate/xcode-project)
such as `App-Tuist` during migration. Check both generated project and
workspace paths for collisions before generation. Preserve the original
project and all user edits.

- Map target edges, products, build scripts and resources in `Project.swift`.
  Preserve script order and input/output lists. Reuse shared xcconfigs.
- Check `Tuist.swift` for generation defaults. Map multi-project schemes
  and test actions in `Workspace.swift` as needed.
- Match the original dependency revisions, product types, plugin execution
  and resource bundle access. Choose the [integration per product](../tuist-workspace-navigator/SKILL.md#dependency-integration).

## Verify both graphs

[Generate the full workspace](../tuist-workspace-navigator/SKILL.md#generate-and-verify)
and repeat the original build against its corresponding scheme. Compare
effective settings and actual test identities, counts, skips and failures.
A generated scheme may omit the app host or a test target.

Launch both products on the same destination. For [iOS Simulator](../ios-simulator-debugger/SKILL.md#build-and-launch)
derive each app path and identifier from its own build settings. Check
localized resources, embedded frameworks and extensions. When distribution
is in scope, compare archived entitlements and the existing export workflow.

Report the files changed, commands, observed differences and remaining
parity gaps. Separate intentional changes from migration regressions.
