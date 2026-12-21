# SwiftPM build checks

## Check library source compatibility

In a trusted package, set `BASELINE` to the supported release tag or commit
available locally. Check [SwiftPM's comparison command](https://docs.swift.org/latest/documentation/packagemanagerdocs/packagediagnoseapibreakingchange/)
on the selected toolchain. The comparison builds code from both revisions.

```bash
swift package diagnose-api-breaking-changes --help
swift package diagnose-api-breaking-changes "$BASELINE"
```

Confirm the expected library modules were compared. Use `--products` or
`--targets` to narrow the check deliberately. Record any allowlist. A failed
baseline build leaves compatibility unknown.

Build the **same client source** against the release first, then the
candidate. Change only the library revision, use separate scratch paths
and match the client's compiler, language mode, SDK, traits and other pins.
Run its tests too. An API comparison can miss overload resolution changes.
For example, start with the first declaration and then add the second.

```swift
public func decode(_ value: Int?) {}
public func decode(_ value: String?) {}
```

An existing client that imports the library and calls `decode(nil)`
now fails with an ambiguous call, even though the original API remains.
Try a distinct argument label on the new overload and rebuild that same
client. Casting `nil` in the client would conceal the source break.
Report runtime behavior and binary compatibility only if tested separately.

## Separate build engines

SwiftPM 6.3 previewed Swift Build. In SwiftPM 6.4 it became the default.
Record `swift package --version`, `swift build --help`, explicit overrides
and the exact command. A package using older manifest APIs can still
build with the latest engine.

If the active tools offer both engines, compare a suspected regression
on the same checkout with the same resolved dependencies. Add the
original configuration, product, traits and SDK arguments to both runs.
Choose two fresh scratch directories outside the source tree.

```bash
swift build --build-system swiftbuild --scratch-path "$NEW_SCRATCH" -v
swift build --build-system native --scratch-path "$OLD_SCRATCH" -v
```

Use the failing subcommand, such as `swift test`, in both runs. The deprecated
native engine is a temporary control. Keep the original failure visible.
For timing, compare repeated runs in each directory with the same cache
policy. Separate fetch time, cold builds and no-change rebuilds. Preserve
outputs until the diagnosis is complete.

- Locate products with `swift build --show-bin-path` using matching flags.
  Update scripts that assume a directory layout or a single test runner.
- Check Apple resource rules for catalogs, storyboards and Metal. Check
  platform support for `--static-swift-stdlib` when a formerly ignored
  option now fails. Swift Build already integrates the Swift driver.
- On supported versions, `swift build --print-pif-manifest-graph` shows
  the graph sent to Swift Build. Confirm actual tasks with the build log.
  An `xcodebuild` benchmark of a package measures the Xcode scheme.

See the [SwiftPM 6.4.3 release notes](https://github.com/swiftlang/swift-package-manager/blob/swift-6.4.3-RELEASE/Sources/PackageManagerDocs/Documentation.docc/ReleaseNotes/6.4.md)
for compatibility issues, including the dependency import check.

## Resolve the actual dependency edge

- Compare `swift package dump-package` and `swift package describe --type json`.
  Inspect tools version, platform conditions, products, per-target Swift
  settings and build tool plugins. For transitive package edges use
  `swift package show-dependencies --format json` when resolution is appropriate.
- For Xcode, follow `XCLocalSwiftPackageReference` or
  `XCRemoteSwiftPackageReference` through `XCSwiftPackageProductDependency`
  to the consuming target. Compare the resolved revision with the
  requirement. Check `xcshareddata/swiftpm/Package.resolved` under the
  selected workspace, or the project's embedded `project.xcworkspace`
  when building the project directly. A standalone package has its own
  root lockfile. For [pinned CI builds](https://developer.apple.com/documentation/xcode/building-swift-packages-or-apps-that-use-them-in-continuous-integration-workflows)
  reproduce `-disableAutomaticPackageResolution` where used. It restricts
  dependency versions and can still require network access.
- For tools version 6.0+, distinguish package cycles from target cycles.
  A cycle in the package graph can be valid if its target graph is acyclic.
  Trace the build edge that closes a target cycle before extracting a contract.

## Resolve dependency failures

Save a copy of each relevant `Package.resolved` before diagnosis.
`swift package resolve`, `update`, `show-dependencies` and most builds
can rewrite it. Diagnose in a disposable checkout or separate scratch
path and diff the lockfile afterward. A separate scratch path still shares
the lockfile. Undo only changes made by this probe, preserving pre-existing
and concurrent edits. Leave requested dependency updates in place.

- **Version conflict:** the error names the root and transitive
  requirements that cannot both hold. Compare them with the
  [failure scenarios](https://github.com/swiftlang/swift-package-manager/blob/swift-6.4.2-RELEASE/Sources/PackageManagerDocs/Documentation.docc/Dependencies/ResolvingDependencyFailures.md).
  Use `swift package update --dry-run [PACKAGE]` to preview changes
  without saving them. Propose the smallest requirement change and its
  release evidence. A library's own lockfile is ignored by its consumers.
- **Pinned builds:** `--force-resolved-versions` fails when the lockfile
  is missing or out of date with the manifest. Treat that as drift to
  report, not a reason to delete the file. Xcode uses
  `-disableAutomaticPackageResolution` for the same policy.
- **Authentication:** reproduce `git ls-remote` on the exact URL with the
  same user and Git configuration. Source dependencies use Git credentials.
  Registry and artifact downloads can use the keychain or netrc. For
  `xcodebuild` check `-scmProvider system` versus `xcode`. Never print
  tokens, netrc contents or credential URLs. Ask the user to fix access.
- **Cache or checkout corruption:** for a checksum, fingerprint or
  repository error, first retry with a fresh `--scratch-path`. Use
  `--disable-dependency-cache` to bypass the shared cache for one run, or
  `-disablePackageRepositoryCache` with `xcodebuild`.
  A fingerprint mismatch can mean a moved tag. Report it before trusting
  the new content. Purge shared caches only with the user's approval.

Report the failing command, the conflicting edge, the lockfile diff and
whether network access was used.

## Traits and conditional dependencies

[Swift 6.1](https://www.swift.org/blog/swift-6.1-released/) introduced
package traits. Inspect declarations, default traits, the consuming
manifest's dependency requests and CLI selection. In
[Swift 6.3+](https://www.swift.org/blog/swift-6.3-released/) use
`swift package show-traits --format json` for declarations and
`--package-id ID` to inspect a dependency. Verify enabled conditions in
the actual compile log. Multiple consumers can enable additional traits.

When supplying `--traits`, preserve the desired defaults explicitly.
For example, if `show-traits` reports the group `default` and a trait
`Extra`, use `--traits default,Extra`. Some help text suggests `defaults`.
Verify the spelling against the reported names and a real build. Compare
with `--disable-default-traits` only for a supported minimal configuration.
Check the same selection when building, running and testing.

## Diagnose repeated work

- Compare target triple, SDK, architecture, toolchain, language mode,
  actor isolation, upcoming features and compile flags. Host tools, macros
  and target libraries can legitimately build different variants.
- Inspect the plugin's declared inputs and outputs, invocation count and
  generated-file changes. Time a no-op rebuild before changing a generator.
- [Swift 6.2](https://www.swift.org/blog/swift-6.2-released/) added prebuilt
  SwiftSyntax support. Swift 6.3 extended it to qualifying shared macro
  libraries. Confirm download, reuse or compilation in the active toolchain
  before attributing cost to SwiftSyntax.
- For re-exported imports, test-only dependencies and large targets, use
  one controlled edit to establish actual downstream invalidation. Verify
  consumers and compare incremental savings with any new module, resource
  or linking cost. Keep app-hosted tests that require the app.
