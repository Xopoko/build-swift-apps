---
name: swiftpm-build-inspector
description: Check Swift package API compatibility, resolve version conflicts, authentication and cache failures, or investigate SwiftPM build overhead, Swift Build regressions, traits, version pins, plugins, macros and duplicate modules.
---

# SwiftPM Build Inspector

For [library source compatibility](references/spm-analysis-checks.md#check-library-source-compatibility)
compare the API against a release and rebuild an unchanged client against
both revisions. Report the API diagnostics and client result separately.

For performance, start with the command that regressed and the
[toolchain and target settings](../../shared/swift-toolchain.md).
Keep SwiftPM CLI and Xcode measurements separate. Identify checkout,
resolution, package planning, plugin work, host compilation, target
compilation and linking in the log. Follow the expensive task back to
the consuming target.

- For engine changes, traits, module variants or macro costs use the
  [package checks](references/spm-analysis-checks.md).
- For version conflicts, pinned-build drift, authentication or cache
  failures, follow [dependency resolution](references/spm-analysis-checks.md#resolve-dependency-failures).
  Preserve `Package.resolved` unless asked to update dependencies.
  For scratch lock waits see [locks and reuse](../macos-swiftpm-runner/references/scratch-and-locks.md).
- For package-first projects compare the evaluated manifest with the
  resolved graph. For Xcode trace the product reference to the app
  target and check the selected workspace's lockfile. In an IDE build,
  use [`GetBuildLog`](../../shared/xcode-mcp.md#build-and-diagnostics)
  to distinguish resolution from repeated plugin work. A pin alone proves no usage.
- Start with `xcrun xcodeproj pkg list --project App.xcodeproj` when available.
  The helper below scans `project.xcproj` or legacy `project.pbxproj` offline.
  Extended JSON uses macOS plutil. The legacy scan matches conventional
  Xcode formatting and can miss generated variants. Confirm an empty scan
  against the project. Only add `--check-tags` for an authorized remote
  lookup after inspecting and trusting the repository URLs.
  Set `PLUGIN_ROOT` to the installed plugin directory.

```bash
python3 "$PLUGIN_ROOT/skills/swiftpm-build-inspector/scripts/check_spm_pins.py" --project App.xcodeproj
```

Check version compatibility, release policy and intentional branch
tracking before recommending a different requirement. A failed tag
lookup leaves availability unknown. Preserve lockfiles during diagnosis.

Report the measured task, affected targets, configuration, warm versus
cold behavior and [verification plan](../../shared/build-optimization/references/recommendation-format.md).
For non-package bottlenecks use `xcode-project-auditor` or `xcode-compile-profiler`.
