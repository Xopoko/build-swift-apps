---
name: tuist-workspace-navigator
description: Generate a Tuist workspace for daily development, target selection, builds and tests.
---

# Tuist Workspace Navigator

Find the owning Tuist manifests and repository wrapper on the build Mac.
Check the pinned version and supported flags. Change manifests, source or
shared configuration and regenerate. Avoid editing generated projects.

## Defaults

- Run generation non-interactively:
  ```bash
  tuist generate --no-open
  ```
- Build and test with `xcodebuild` against the generated workspace.
- Regenerate after manifest, dependency, target graph, or resource layout
  changes.
- Run `tuist install` before generation when package dependencies changed.

## Focused Generation

Prefer smaller generated graphs when working on one feature or target:

```bash
tuist generate AppFeature AppFeatureTests --no-open
tuist generate tag:feature:payments --no-open
```

Use tags already defined in the project's manifests.

## Manifest Guidance

- Prefer file-system-synchronized buildable folders when the project uses them;
  keep paths aligned with the real source tree.
- Do not overlap broad source/resource globs with buildable folders.
- Keep build configurations aligned between local targets and external
  dependencies.
- Treat `.intentdefinition` as source and avoid double-including localization
  files such as `.xcstrings`, `.strings`, and `.stringsdict`.
- Keep package product type overrides deliberate; making every dependency
  dynamic can hide linker problems and hurt launch time.

## Build

Resolve `UDID` from available devices and use the same destination for tests.

```bash
xcodebuild build \
  -workspace App.xcworkspace \
  -scheme App \
  -destination "platform=iOS Simulator,id=$UDID"
```

## Test

Prefer narrow `xcodebuild test` selectors for iteration:

```bash
xcodebuild test \
  -workspace App.xcworkspace \
  -scheme AppTests \
  -destination "platform=iOS Simulator,id=$UDID" \
  -only-testing:AppTests/MySuite/testExample
```

If a narrow selector runs zero tests, broaden to the suite or target and report
that the selector did not match.

## Troubleshooting

If generation, build, or launch fails, use the [Tuist generation doctor](../tuist-generation-doctor/SKILL.md).

Report the generated workspace path, scheme, command, and final build/test
result.
