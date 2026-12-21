# Working with Xcode MCP

Use the connected Apple bridge when it exposes the needed tool and sees
the intended checkout. Read only the relevant section below. Check the
live schema. Tool names here omit client prefixes. Older bridges may use
window tabs instead of workspaces. Use the handles that server returns.

## Choose the smallest check

Before handing off, check which host can reach the project, build products
and device. Confirm the executor can use the required tools, including
input synthesis for interactive checks. A successful session start alone
cannot establish this. Keep one owner for input. If the executor lacks
access, keep the check with the authorized host or use the existing UI
test. Avoid adding an entire test target for one inspection.

| Question | First check |
| --- | --- |
| Diagnostics for this edit | `XcodeRefreshCodeIssuesInFile`, then build the affected target for integration |
| Static layout | [RenderPreview](xcode-runtime.md#preview) |
| Behavior on an installed app | [Device session](xcode-runtime.md#device-input) or the [physical device workflow](../skills/ios-device-debugger/SKILL.md) |
| A known test | [GetTestList and RunSomeTests](test-plans.md#xcode-mcp) |
| Custom flags, wrapper or isolated build directory | Keep the exact project command |

## Workspace

1. For an existing session, call `XcodeListWorkspaces`. Match the absolute
   container path on the build Mac, including the worktree. Prefer the
   project's owning workspace over a nested project. Never pick the first
   open window by position. For a known closed container, use
   `XcodeOpenWorkspace` with `path` set to the absolute `.xcworkspace` or
   `.xcodeproj` path. Opening can trigger resolution and access prompts.
2. Keep the returned `workspaceIdentifier` for every scoped call. A path
   can fail even where the schema accepts it. On a stale handle, list again
   and rematch the path. After a timeout check the actual state before
   retrying an edit, test or launch. Never repeat a write solely because
   the connection dropped.
3. Check only selections that matter. Use `XcodeListSchemes` and
   `XcodeListRunDestinations` for a build or run. For tests also check
   `XcodeListTestPlans`. Distinguish shared schemes, eligible destinations,
   generic build targets, Simulator and physical devices. Use the existing
   selection if correct. For a temporary switch, remember the original.
   `XcodeSwitchScheme` takes `schemeName` (use `disambiguatedName` on
   collisions). Recheck the plan and destination after switching. Pass the
   exact `displayTitle` to `XcodeSwitchRunDestination` and `testPlanName`
   to `XcodeSwitchTestPlan`. Avoid changing a user's active run.
4. Restore temporary selections if still yours. Use `XcodeCloseWorkspace`
   only for a workspace you opened for temporary work. Leave the user's
   session intact. Keep identifiers, dumps and local artifact paths out of Git.

A listed tool can still require approval. For an unapproved agent, opening
the intended project can present Xcode's scoped request. Respect denial.
Do not switch transports to bypass a denied operation.
For missing tools use the skill's CLI or IDE steps on the correct host.
If the task explicitly tests MCP, report the failed step separately.
[Connection checks](../docs/INSTALL.md#mcp-servers)

## Files and settings

- Resolve navigator paths via `XcodeLS`, `XcodeGlob` or scoped `XcodeGrep`.
  They can differ from filesystem paths. Check truncation and package
  boundaries. Use `XcodeRead` with a limited range. Omit displayed line
  numbers when supplying a unique `oldString` to `XcodeUpdate`.
- `XcodeWrite` can overwrite an existing file. Check for collisions before
  creation. For groups or moves check the disk effect of `XcodeMakeDir`
  and `XcodeMV`. With `XcodeRM` distinguish removing a reference from
  deleting files. Review the diff, membership and synchronized folders.
  Keep generated files under their generator and use normal file edits for
  repository files outside Xcode.
- Match `XcodeListTargets` by name and `containingProjectPath`. Pass the
  latter as `projectPath` when needed. Inspect `GetTargetBuildSettings`
  for the intended target. Trace inheritance to the configuration, xcconfig
  or manifest. Confirm the effective value for a specific SDK or Release
  configuration with the matching build command.
- For one file's additional flags use `GetFileCompilerFlags` with
  `targetName` and navigator `filePath`. Supply `projectPath` for ambiguous
  targets. An empty value can mean membership with no extra flags. For
  Swift verify module-wide flags and the frontend invocation as well.
- For an authorized target-wide change, `UpdateTargetBuildSetting` takes
  a string `buildSettingValue` (including `NO`). Omitting the value deletes
  the setting. Preserve inherited flags. Use the owning file for conditional
  overrides. Reread, diff and rebuild the affected target.

## Build and diagnostics

For a single file use `XcodeRefreshCodeIssuesInFile`. To verify the active
scheme use `BuildProject`, inspect `buildResult` and errors, then narrow
`GetBuildLog` by severity, pattern or glob. It can describe an in-progress
or previous build. Correlate with the action and use its `fullLogPath` if
needed. Avoid dumping the entire log. A build for testing does not run tests.

Choose one execution path. Preserve the repository command for custom
configuration, CI parity, SwiftPM, archiving or controlled timing. Never
silently widen a selection or rebuild after an ambiguous failure. See
[tests](test-plans.md#xcode-mcp) and [runtime checks](xcode-runtime.md).

## Documentation and app localization

For SDK questions use `DocumentationSearch` with public API terms and
optional framework names. Check the declaration and availability against
the target SDK. Cite the applicable public Apple page. For an isolated
behavior probe, `RunCodeSnippet` builds and executes code in a source
file's target. Use only a trusted, side-effect-free example in an allowed
execution context. Verify production behavior separately.

For an availability error, check the exact overload, generic constraints
and protocol conformance in the target SDK. The type can predate the
conformance. Compile the smallest use at the existing minimum OS and
language mode. Consider an older API or a guarded path with a tested
fallback before proposing a higher deployment target. Report the affected
platforms. See [SDK and language checks](swift-toolchain.md#interpret-the-evidence).

For custom resources, bulk translation or a default-language change follow
[app localization](../skills/swift-localization/SKILL.md).
For in-app string catalogs check the live prerequisites first. When
available, load Apple's `xcode-integration:translation-coordinator` before
`LocalizationPlanner` or `StringCatalogRead` and `xcode-integration:translation`
before `StringCatalogContext` or `StringCatalogEdit`. The planner can change
the project. Reserve it for requested language additions or whole-project
translation. Scope reads and edits to file, locale and key. Preserve
placeholders, plurals and device variants. If prerequisites are missing,
use the existing catalog workflow. Review the diff and render the locale.
Store listings and IAP names use the [store workflows](../skills/build-swift-apps/references/release.md).
