# Build optimization experiments

Select one change from the measured bottleneck. Use the same scheme and
toolchain before and after. Keep the uninstrumented build for the final
comparison and run the affected tests.

## Configuration

Try one build setting per invocation before editing the project.
See [settings and tradeoffs](../../../shared/build-optimization/references/build-settings-best-practices.md).
For example, measure compilation caching with
`--extra-arg=COMPILATION_CACHE_ENABLE_CACHING=YES` in the benchmark helper.
Check cache hits under the actual compiler and build configuration. A
warm compilation cache and an incremental build reuse different work.
Keep Debug symbols, required architectures, language mode and concurrency
checks consistent.

## Generated sources

A script generating constants from JSON can declare the following build
phase inputs and output.

```text
Input  $(SRCROOT)/scripts/generate-constants.sh
Input  $(SRCROOT)/Config/constants.json
Output $(DERIVED_FILE_DIR)/GeneratedConstants.swift
```

Have the generator avoid replacing byte-identical output. Verify the
phase runs on a clean build and after changing either input. Check that
a no-op rebuild skips it, deletion recreates it, and consumers compile
the new output. For SwiftPM build-tool plugins, inspect the declared
command inputs and outputs in the plugin implementation.

## Type-checking

For a measured long expression, constrain one intermediate type. Here
`value` and `threshold` are already `Double` and `items` is an array.

```swift
let values: [Double] = items.map { $0.value }
let total = values.filter { $0 > threshold }.reduce(0, +)
```

Check result type, overload choice, allocation and evaluation order.
Avoid converting a lazy sequence to an array solely for a timing warning.
For closures, preserve inferred actor isolation and sendability when
introducing a type. With SwiftUI, verify state lifetime and dependencies
after extracting an expensive builder branch.

## Dependency graph

If two features depend on each other through shared contracts, move only
those contracts into a third target. This changes the package's
`targets` array.

```swift
.target(name: "SharedContracts"),
.target(name: "FeatureA", dependencies: ["SharedContracts"]),
.target(name: "FeatureB", dependencies: ["SharedContracts"]),
```

Verify imports, access control, platform conditions, traits, default
isolation and package products. Measure the actual downstream work after
changing one implementation and then a shared declaration. A new module
can add packaging or linking costs. Check the
[SwiftPM graph](../../swiftpm-build-inspector/references/spm-analysis-checks.md)
before attributing any gain.
