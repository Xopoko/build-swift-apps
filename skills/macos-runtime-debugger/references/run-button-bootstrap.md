# Reusable macOS Build and Run

For a requested reusable action, point it at the project's working scheme,
script or product. Add a script only if needed, following project conventions.

Resolve paths relative to the script's project root so the loop can run from
another working directory. Build the selected Xcode scheme or SwiftPM product
and stop on failure before attempting launch. If replacement is needed,
quit only the previous instance owned by this loop after a successful build.
Protect unsaved documents and avoid process-name-wide termination. Open a GUI app with
`/usr/bin/open -n "$app_bundle"`. Run a CLI product directly.

Test the requested action. For debugging, preserve the GUI bundle context
when attaching LLDB. For logs, filter by process or subsystem. Verify the
fresh process against its executable path or check the CLI exit status.

## SwiftPM GUI Bundle

Prefer an existing packaging step when the app needs signing, entitlements
or embedded frameworks. For a minimal local host, build the executable with
`swift build --product "$PRODUCT"`. Get its output directory from
`swift build --show-bin-path` with the same configuration and scratch path.
Put the executable under
`Contents/MacOS/` in a project-local `.app` bundle. Set these values in
`Contents/Info.plist` from the app's identity and deployment target.

| Key | Value |
| --- | --- |
| `CFBundlePackageType` | `APPL` |
| `CFBundleExecutable` | File name of the staged executable |
| `CFBundleIdentifier` | The app's bundle identifier |
| `CFBundleName` | The app's name |
| `LSMinimumSystemVersion` | The app's minimum macOS version |
| `NSPrincipalClass` | `NSApplication` for the minimal AppKit or SwiftUI host |

Copy any resources the app needs. Launch the bundle with `/usr/bin/open -n`.

## Codex Run Action

When requested, update `.codex/environments/environment.toml` after the
entrypoint works. Reuse the existing Run action or add one if absent.
Preserve unrelated setup and actions. Adapt the example command to the
project's entrypoint.

```toml
version = 1
name = "<project-name>"

[setup]
script = ""

[[actions]]
name = "Run"
icon = "run"
command = "./script/build_and_run.sh"
```
