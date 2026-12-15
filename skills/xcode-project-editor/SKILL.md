---
name: xcode-project-editor
description: Create or edit native Xcode projects, targets, synchronized folders and package links. Configure security settings or adopt C bounds safety. Convert project.pbxproj to project.xcproj or evaluate replacing a generator.
---

# Xcode Project Editor

Check which file owns the graph. Use a native project for a new app and
SwiftPM for reusable libraries unless the task needs a generator. If Tuist,
XcodeGen or another tool generates the project, edit its manifest. For an
explicit migration away from a generator, keep a separate comparison build.
Inventory shared schemes, test plans, scripts, signing, generated resources,
module caching and selective tests before removing anything.

For requested hardening changes use the [security settings guide](../../shared/apple-skills.md#xcode-security-settings).
For C pointer annotations and compiler adoption use [C bounds safety](../../shared/apple-skills.md#c-bounds-safety).
For an audit alone use the [read-only workflow](../xcode-project-auditor/SKILL.md).

For a new project or target use [Xcode templates](references/creation.md#use-a-template-in-xcode-mcp)
or the [native CLI example](references/creation.md#create-a-native-app).
A synchronized folder picks up new files. Check membership and exclusions
before adding explicit references.

## Inspect and edit

For [settings in Xcode MCP](../../shared/xcode-mcp.md#files-and-settings)
check existing values, types and configuration ownership. Use `AddInfoPlist`
or `AddEntitlement` for requested keys. Verify the built plist or signed
entitlements and the target's capabilities.

```bash
xcrun xcodeproj target list --project "$PROJECT"
xcrun xcodeproj target info --target "$TARGET" --project "$PROJECT"
xcrun xcodeproj pkg list --project "$PROJECT"
```

Use current phase indices from target info. Check `xcrun xcodeproj help pkg add`
for the required version rule and link the requested product to the correct
target. Compare raw settings with effective `xcodebuild -showBuildSettings`
for the same configuration. Preserve xcconfig inheritance and Swift mode.
Review the diff, build affected schemes and run the relevant tests.

## Convert only on request

Check that all project readers support [Xcode's JSON format](https://developer.apple.com/documentation/xcode/updating-your-xcode-project-configuration-file-format)
(Xcode 27+, default from 27.2), including CI and project generators.
The outer `.xcodeproj` bundle stays in place. In Xcode's File inspector
choose Project Document > Project Format > JSON. With Xcode 27.2 the
equivalent command on a backed-up, hand-maintained project is
`xcodebuild -project "$PROJECT" -convert-project "Xcode Project"`.
Check for exactly one of `project.xcproj` and `project.pbxproj`. The
former can contain trailing commas. Inspect it using `xcrun xcprojformatter "$PROJECT"`.
Avoid regex rewrites. Preserve the pre-conversion files for rollback.

Compare `xcodebuild -list -json`, shared schemes, effective settings,
package pins, build products and tests before and after. Check scripts
that read the old file directly. Restore the original files if parity
fails, preserving unrelated edits.
