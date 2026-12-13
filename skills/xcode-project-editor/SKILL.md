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

## Use a template in Xcode MCP

For an authorized new project, use `XcodeListTemplates` with `kind` set
to `project`. Filter by platform and query the chosen `templateIdentifier`
for its options. For `XcodeNewProject` supply that identifier, `productName`
and the absolute parent `destinationPath`. Check the new subdirectory
is free. Use the project's organization ID and string-valued options.
Leave signing team selection alone unless specified. Check the returned
`projectPath`, [open that exact container](../../shared/xcode-mcp.md#workspace)
and verify `XcodeListTargets` even if `createdTargets` is empty.

For an existing project list templates of kind `target`. Use `XcodeNewTarget`
with the intended owner and, when needed, the embedding app. Check the
returned target name, additional targets, scheme and membership before
building. For native settings see [target edits](../../shared/xcode-mcp.md#files-and-settings).
Use `AddInfoPlist` or `AddEntitlement` only for requested keys after
checking existing values, types, capabilities and configuration ownership.
Review changes and verify the built plist or signed entitlements.

## Create a native app

For CLI creation, check `xcrun xcodeproj help init` on the build Mac. The
[Apple CLI](https://developer.apple.com/documentation/xcode/xcode-command-line-tool-reference)
edits project files. Use Xcode for workspace and scheme creation or when
the CLI lacks the needed operation. Check every developer and CI Xcode
version before adopting the [JSON format](https://developer.apple.com/documentation/xcode/updating-your-xcode-project-configuration-file-format).

Example for a new iOS app in an empty directory on Xcode 27.2. Replace
the name, bundle ID and deployment minimum. For Mac use `macosx` and
`MACOSX_DEPLOYMENT_TARGET`. Keep tests and generated outputs outside
the app's synchronized folder.

```bash
set -e
mkdir Sources
cat > Sources/DemoApp.swift <<'SWIFT'
import SwiftUI
@main struct DemoApp: App {
    var body: some Scene { WindowGroup { Text("Hello") } }
}
SWIFT
xcrun xcodeproj init Demo.xcodeproj
xcrun xcodeproj target add Demo --product-type application
xcrun xcodeproj target phase add --target Demo sources
xcrun xcodeproj group add Sources --filesystem-path Sources
xcrun xcodeproj group include --group Sources --target Demo
xcrun xcodeproj setting set SDKROOT iphoneos
xcrun xcodeproj setting set SWIFT_VERSION 6.0
xcrun xcodeproj setting set IPHONEOS_DEPLOYMENT_TARGET 18.0
xcrun xcodeproj setting set PRODUCT_BUNDLE_IDENTIFIER com.example.Demo --target Demo
xcrun xcodeproj setting set ALWAYS_SEARCH_USER_PATHS NO
xcodebuild -project Demo.xcodeproj -scheme Demo -destination 'generic/platform=iOS Simulator' build
```

`init` creates an empty project. Add phases for resources or linked
frameworks when needed. A synchronized folder picks up new files, so
check exclusions and membership before adding explicit references.
For launch, select a [real Simulator destination](../ios-simulator-debugger/SKILL.md).

## Inspect and edit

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
