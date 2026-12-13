# Measure Swift compilation

## Preserve the failing build path

For Xcode use the diagnostic helper with a dedicated DerivedData directory.
For a SwiftPM CLI package, keep the same build system, SDK, target, traits
and configuration. This example adds diagnostic flags to a target build
in an isolated scratch directory.

```bash
swift build --target Shop --scratch-path "$DIAGNOSTIC_SCRATCH" -v \
  -Xswiftc -Xfrontend -Xswiftc -warn-long-expression-type-checking=100 \
  -Xswiftc -Xfrontend -Xswiftc -warn-long-function-bodies=100
```

Set `DIAGNOSTIC_SCRATCH` to a separate writable directory first. Inspect
the verbose driver invocation for the flags and confirm a source compile
actually ran. A cached result, no-op build or suppressed warning can give
an empty report. The output format differs by build system and toolchain.
A standalone `swiftc -typecheck` reproduction needs the original imports,
SDK, platform, language mode and feature settings.

## Match the measurement to a fix

| Observation | Investigate | Verify |
| --- | --- | --- |
| Slow expression or function | Narrow overloaded operators, give ambiguous closures a result type, or split an expensive chain at a typed boundary | Compare the same expression and its enclosing function across several compiles |
| SwiftUI result builder | Isolate one expensive branch, preserving state ownership and view identity | Check compilation, navigation and state lifetime |
| Module planning without compiles | Trace invalidated script inputs, tool or SDK changes and generated files | Compare unchanged builds and a real source edit |
| Repeated scans or module emission | Compare actual target triples, language modes, feature flags, module maps and bridging headers | Confirm which variants the target needs and which gate later work |
| Expensive Swift macro | Separate building the host plugin from expanding it in a target | Compare host and target task times and a representative incremental build |

## Avoid false improvements

- A long function timing can include the expression reported inside it.
  Do not sum those durations or treat repeated diagnostics as serial time.
- Tightening access, changing class identity, adding `final`, or splitting
  a module changes the API or semantics in some projects. Require a
  measured reason and verify consumers first.
- Preserve actor isolation, warning policy, optimization and ABI. Keep
  diagnostics out of release flags. Re-run the uninstrumented benchmark
  and affected tests before attributing a speedup.
