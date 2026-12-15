# Create native Xcode projects and targets

## Use a template in Xcode MCP

For an authorized new project, use `XcodeListTemplates` with `kind` set
to `project`. Filter by platform and query the chosen `templateIdentifier`
for its options. For `XcodeNewProject` supply that identifier, `productName`
and the absolute parent `destinationPath`. Check the new subdirectory
is free. Use the project's organization ID and string-valued options.
Leave signing team selection alone unless specified. Check the returned
`projectPath`, [open that exact container](../../../shared/xcode-mcp.md#workspace)
and verify `XcodeListTargets` even if `createdTargets` is empty.

For an existing project list templates of kind `target`. Use `XcodeNewTarget`
with the intended owner and, when needed, the embedding app. Check the
returned target name, additional targets, scheme and membership before
building. For native settings see [target edits](../../../shared/xcode-mcp.md#files-and-settings).

## Create a native app

For CLI creation, check `xcrun xcodeproj help init` on the build Mac. The
[Apple CLI](https://developer.apple.com/documentation/xcode/xcode-command-line-tool-reference)
edits project files. Use Xcode for workspace and scheme creation or when
the CLI lacks the needed operation. The [JSON format](https://developer.apple.com/documentation/xcode/updating-your-xcode-project-configuration-file-format)
requires Xcode 27 or later and is the default starting in 27.2. Check
developer and CI versions and any project readers before adopting it.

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
For launch, select a [real Simulator destination](../../ios-simulator-debugger/SKILL.md).
