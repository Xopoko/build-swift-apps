---
name: xcode-project-auditor
description: Audit Xcode security settings, compiler warnings and static analysis, or find unnecessary build work in schemes, dependencies and scripts.
---

# Xcode Project Auditor

For native graphs inspect the [project and targets](../xcode-project-editor/SKILL.md#inspect-and-edit)
in either format. Leave the file format unchanged during an audit.

With [Xcode MCP](../../shared/xcode-mcp.md#files-and-settings) compare
`GetTargetBuildSettings` for the actual producer and consumer. For a
single outlier inspect `GetFileCompilerFlags`. Confirm Swift flags in
the module invocation. Keep an audit read-only.

For a security review use [Apple's audit guide](../../shared/apple-skills.md#xcode-security-settings).
Report effective values, applicable protections, compatibility risks and
unverified targets. Skip the timing workflow below unless build performance
is also in scope.

Start with the selected scheme, project or workspace, configuration,
destination and Xcode version. For a source-only audit, label suspected
costs and provide a verification command. For measured delays, locate
the task in the build timeline and follow the dependency holding up
completion. Separate clean, unchanged and source-edit behavior.

- For unexpected script runs, serial targets or repeated packaging, use
  the [project checks](references/project-audit-checks.md). Find the
  invalidating input before changing a phase or splitting resources.
- For a settings issue, inspect matching `xcodebuild -showBuildSettings`
  per target and confirm the flag in the actual command. Trace the value
  to the owning xcconfig, project or generator. Check the
  [tradeoffs](../../shared/build-optimization/references/build-settings-best-practices.md)
  and preserve [Swift mode and isolation](../../shared/swift-toolchain.md).
- For package graph or build plugin costs, follow the consumer into the
  [SwiftPM inspection](../swiftpm-build-inspector/SKILL.md).

Report the affected target, evidence, proposed change, risk and the
[measurement](../../shared/build-optimization/references/recommendation-format.md)
that would verify it. Consult [Xcode references](../../shared/build-optimization/references/build-optimization-sources.md#xcode)
for settings whose defaults vary across versions.
