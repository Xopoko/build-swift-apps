# Swift 6 migration decisions

## Moving targets from Swift 5 to 6

With the existing language mode, use `SWIFT_STRICT_CONCURRENCY=complete`
on the affected Xcode target or `swift build -Xswiftc -strict-concurrency=complete`
for a package build. Check tests separately. Resolve warnings at the owner
of the state. Swift 6 mode enforces complete checking. An individual
dependency can still be built in a different mode.

For a mixed package already on tools 6.0+, declare the compatibility target
explicitly. This example assumes a library named Core and its test target.

```swift
// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "Core",
    targets: [
        .target(name: "Core", swiftSettings: [.swiftLanguageMode(.v5)]),
        .testTarget(name: "CoreTests", dependencies: ["Core"])
    ]
)
```

The test target defaults to mode 6. Remove the Core override once its
consumers and tests pass in mode 6. A package-wide `swiftLanguageModes`
list describes supported modes. Listing both modes does not build both.
For older manifests use the [migration guide's compatible settings](https://www.swift.org/migration/documentation/swift-6-concurrency-migration-guide/enabledataracesafety/).

## Choosing a feature

| First relevant release | What to check before editing |
| --- | --- |
| [6.0](https://www.swift.org/blog/announcing-swift-6/) | Strict concurrency and region-based isolation change transfer diagnostics. A typed `throws(Failure)` contract affects callers. Preserve existing error types unless a narrower public API is intended. |
| [6.1](https://www.swift.org/blog/swift-6.1-released/) | If a missing symbol depends on package traits, compare the selected traits, defaults and minimum tools version. Check both the default and opt-in builds. |
| [6.2](https://www.swift.org/blog/swift-6.2-released/) | Default actor isolation, caller-isolated async execution and isolated conformances have separate controls. Check the [defining module](../../swift-concurrency/references/isolation.md). Strict memory safety is opt-in. |
| [6.3](https://www.swift.org/blog/swift-6.3-released/) | Use `Module::name` for an ambiguous import and `@c(symbol_name)` for a C-facing Swift function. Preserve ABI and verify the exported symbol when replacing underscored attributes. |
| [6.4](https://www.swift.org/blog/swift-6.4-released/) | SwiftPM's default build system changes. Compare the same build system, products and scratch path. Check async cleanup, Swift Testing interop and Observation against the actual SDK and runtime. |
| [6.4.3](https://forums.swift.org/t/announcing-swift-6-4-3/90941) | For concurrent first-use metadata crashes compare cleanly rebuilt products with the compiler fix. For test environment overrides with similarly prefixed names check the Swift Testing version. The standalone release and an Xcode toolchain can differ. |

## Opt into one change at a time

Check `swiftc -help` and, when supported, `swiftc -print-supported-features`.
Inspect the specific feature's availability and migration support. For example,
Swift 6 mode alone does not require adding `any` at every existential use.
When adopting `ExistentialAny`, distinguish a stored existential (`any P`)
from a generic parameter (`some P`) and a protocol constraint (`T: P`).
Keep `(any P)?` for source compatibility before 6.4.

For an authorized SwiftPM migration, first check `swift package migrate --help`.
On a clean, passing package the following command can apply fix-its **in place**.

```bash
swift package migrate --target Core --to-feature ExistentialAny
```

Review the source and manifest diffs, confirm the intended target actually
enables the feature, and run tests. Skip automatic rewrites for an audit.
See [migration tooling](https://www.swift.org/migration/documentation/swift-6-concurrency-migration-guide/featuremigration/).

## When a warning becomes a build error

Reproduce the exact diagnostic with the same configuration. Compare the
group ID (such as `[#DeprecatedDeclaration]`), compiler flags, manifest
settings and any project-wide warnings-as-errors policy. Check the macro
expansion when a generated declaration triggers the diagnostic.

Swift 6.2 supports group-level warning policy. Swift 6.4 adds
[source-level control](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md),
for example `@diagnose(DeprecatedDeclaration, as: error)` on a declaration.
Prefer fixing the use site. If the task requires a scoped exception, include
the compatibility reason, verify the group and retest outside the scope.
Language errors cannot be downgraded this way.

Keep `-strict-memory-safety` separate from data-race checking. If enabled,
inspect pointer lifetime, bounds and ownership at the unsafe operation.
An `unsafe` expression acknowledges the operation without validating it.
See [Swift memory safety](https://www.swift.org/blog/swift-6.2-released/).
