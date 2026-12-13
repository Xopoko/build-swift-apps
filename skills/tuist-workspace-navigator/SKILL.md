---
name: tuist-workspace-navigator
description: Generate or focus a Tuist workspace for daily development, target selection, builds and tests.
---

# Tuist Workspace Navigator

On the build Mac use the repository wrapper, pinned Tuist version and
project root. Find the owning `Project.swift`, `Workspace.swift`, helpers
and `Tuist.swift`. Edit the manifest or its inputs and regenerate after
graph changes. Generated project edits will be overwritten.

## Dependency integration

Identify the [integration](https://tuist.dev/en/docs/guides/features/projects/dependencies)
for the affected product before resolving anything.

- Tuist maps packages declared in `Tuist/Package.swift` or a root
  `Package.swift` into Xcode targets consumed via `.external(name:)`.
  Run `tuist install` if those dependencies are missing or changed.
  Check custom configuration names in `PackageSettings.baseSettings`
  and preserve intended linkage and revisions.
- Xcode resolves packages declared in `Project.packages` and consumed via
  `.package(product:)`. Use this integration for SwiftPM build tool plugins
  with `.package(product: "Generator", type: .plugin)`. An external macro
  can use either integration. Avoid linking the same product twice.
- With synchronized buildable folders, check target membership before
  adding globs. Verify generated sources, localized resources and scripts
  enter the intended build phase exactly once.

## Generate and verify

For a full workspace use `tuist generate --no-open`. For one feature,
check the pinned CLI help and select an existing target or [manifest tag](https://tuist.dev/en/docs/guides/features/projects/metadata-tags),
for example `tuist generate tag:feature:payments --no-open`. Keep the app
host and dependent tests in scope. Check which modules the active cache
profile replaced with binaries when source edits appear to have no effect.

For [Xcode MCP](../../shared/xcode-mcp.md#workspace) match the freshly
generated workspace. Recheck the focused targets and shared schemes.
Use `BuildProject` for an equivalent IDE run only. Change the manifest
and regenerate for graph fixes. For the command-line run follow below.

Set `WORKSPACE` from successful generation. Inspect shared schemes using
`xcodebuild -list -workspace "$WORKSPACE"`. Set `SCHEME` to the actual scheme
and `DESTINATION` to a compatible target such as `platform=iOS Simulator,id=$UDID` or
`platform=macOS`.

```bash
xcodebuild build -workspace "$WORKSPACE" -scheme "$SCHEME" -destination "$DESTINATION"
```

For tests, verify the selected plan, cases and counts with the
[Xcode test guide](../../shared/test-plans.md#xcode). If zero tests run,
check the generated scheme and selector. Stay within the requested scope.

Report the workspace, focus or cache settings, scheme, command and result.
For failures, [diagnose the failing stage](../tuist-generation-doctor/SKILL.md).
