# Which Swift is this target using?

Start with the command that actually built the failing artifact. A shell,
Xcode, CI, an extension and its host can all use different settings.
Compare the same scheme, configuration and destination.

`swiftc -parse` checks syntax. `swiftc -typecheck` checks types for the
supplied inputs and flags. Rebuild the affected target to verify its
generated sources, dependencies and build settings. A build with
`CODE_SIGNING_ALLOWED=NO` leaves signing and installation unverified.
Use [build and test evidence](build-evidence.md) to report what ran.

For an open project, compare the affected targets with
[Xcode MCP settings](xcode-mcp.md#files-and-settings) and correlate
`GetBuildLog` with the failing build. Verify the compiler and actual
flags separately when Xcode and shell toolchains differ.

## Collect just the relevant fields

Set `PLUGIN_ROOT` to this plugin's absolute root. Run the
[toolchain helper](swift_toolchain.py) on the build host. With no arguments
it probes the compiler on PATH and, on macOS, the one selected by `xcrun`.
The triple is the host default. The project target may be different.

```bash
python3 "$PLUGIN_ROOT/shared/swift_toolchain.py"
swift --version
swift package --version
xcodebuild -version
```

For a trusted project, add **one** of these inputs. Use the actual target
name or omit `--target` to compare all targets. Keep the project's pins and
resolution policy. Manifest evaluation runs Swift code and Xcode may resolve
packages. The helper also accepts a saved JSON file via `--input FILE`.

```bash
swift package dump-package |
  python3 "$PLUGIN_ROOT/shared/swift_toolchain.py" --input - --target Core
```

```bash
xcodebuild -workspace Shop.xcworkspace -scheme Shop -configuration Debug \
  -destination 'platform=macOS' -showBuildSettings -json |
  python3 "$PLUGIN_ROOT/shared/swift_toolchain.py" --input - --target Shop
```

Use a project selector for a standalone Xcode project. An empty Xcode
array can occur for package schemes. Inspect the SwiftPM manifest and
the real build invocation instead. The helper omits arbitrary flags,
environment variables and dependency URLs. Inspect flagged overrides locally.
No settings for a target means the effective defaults still need verification.

When an older compiler rejects a new SDK's module maps, headers or compiler
arguments, reproduce with a matched toolchain and SDK before editing the
app's imports. Compare a minimal target with the same SDK. Lowering the
deployment target still uses the selected SDK's headers.

## Inspect the selected Xcode

For CI drift or missing device tools run
`python3 "$PLUGIN_ROOT/shared/swift_toolchain.py" --environment` in the
failing shell. Compare the system selection with the override, actual tool
paths, SDKs and available Simulator runtimes. A null result means the probe
could not confirm availability. The helper skips runtime discovery if
`xcodebuild -checkFirstLaunchStatus` cannot confirm setup. Inspect errors
with the individual command.
Keep paths local. Run `DEVELOPER_DIR="$developer" xcodebuild -version` with
the intended Xcode's Contents/Developer directory before applying that
override to a build. Leave the global selection unchanged.

On the selected Mac use [Device Hub](https://developer.apple.com/documentation/xcode/managing-your-simulated-and-physical-devices-in-device-hub/)
or the Simulator app found in that installation when a window is requested.
Check the connected client's actual tools separately. A bridge binary
on disk cannot establish client access.

## Interpret the evidence

| Question | Evidence |
| --- | --- |
| Which compiler emitted the code? | Compiler path and version from the build. Check `DEVELOPER_DIR`, `TOOLCHAINS`, PATH and project pins when they disagree. |
| Which language rules apply? | Look for `-swift-version 6` or `-language-mode 6` in the invocation. In Xcode use `SWIFT_VERSION = 6.0`. A 6.4.3 compiler also supports Swift 5 mode. |
| Which manifest API is available? | `swift-tools-version` sets the SwiftPM tools floor. Tools 6.0 default to language mode 6. Check package modes and target overrides before assuming the default. |
| What changes isolation? | Check strict concurrency, default isolation, grouped and individual upcoming features on each target. See [isolation and execution](../skills/swift-concurrency/references/isolation.md). |
| Can the binary call an API? | Check the selected SDK, target triple, minimum OS, API availability and runtime. A newer compiler alone cannot supply an older OS with a framework. |

A compiler patch update does not call for a patch number in the language
mode, manifest or deployment minimum. For example, on Swift 6.4.3 in
mode 5, `#if compiler(>=6.4.3)` is true and `#if swift(>=6)` is false.
Use compiler conditions to hide newer syntax from older parsers. Use
`#if hasFeature(...)` for a specific enabled language feature and
`#available` for runtime availability. Check SDK support separately.

See [Swift version compatibility](https://docs.swift.org/latest/documentation/the-swift-programming-language/compatibility/),
[conditional compilation](https://docs.swift.org/latest/documentation/the-swift-programming-language/statements/)
and [Apple's Xcode matrix](https://developer.apple.com/xcode/system-requirements/).

## Debugging a copied build

When LLDB displays local variables but fails to evaluate a Swift getter,
first verify the selected binary, architecture, debug symbols and compiler.
Use `frame variable` to inspect stored values without invoking a getter.
With Swift 6.4, Darwin dSYMs can omit binary Swift modules. For expression
evaluation, preserve or remap the original build's module paths on the
debug host. Reproduce in a local build with the same toolchain before
changing source or disabling explicit modules. See
[module tracking in debug info](https://www.swift.org/blog/module-tracking-in-debug-info/).
