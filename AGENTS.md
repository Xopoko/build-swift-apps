# Build Swift Apps

Maintain this public skill pack for Swift application development across
Apple platforms, especially iOS and macOS. Keep workflows generic. Exclude
private services, project details, credentials, personal paths and raw logs.
Use ASCII by default.

## Editing

- [README](README.md) lists the skills. Start at
  [build-swift-apps](skills/build-swift-apps/SKILL.md) for runtime routing.
  It is the only implicit Codex skill. Specialists such as
  `swift-migration`, `swift-concurrency` and `swift-testing` also work by explicit name.
- Keep the common commands in [the router](skills/build-swift-apps/SKILL.md)
  aligned with [apple.py](shared/apple.py). Route to existing helpers.
  Keep the caller's directory, arguments and exit status. Test direct
  use without optional tools and preserve full standalone reports.
- Default to Xcode and SwiftPM for new projects. Use `xcode-project-editor`
  for native project changes. Keep generator-owned projects on their manifests.
  Do not auto-start MCP servers or install browser and profiling integrations
  from native profiles. Test changes with the optional tools off PATH.
  Keep [Xcode MCP](shared/xcode-mcp.md) optional. Check tool names and
  arguments against the connected host. Verify changes in a disposable
  workspace and keep session handles and private logs out of examples.
  Route interactive Simulator checks through `ios-simulator-debugger` and
  [Apple device input](shared/xcode-runtime.md#device-input). Keep Apple's
  skills external. Test [Apple skill setup](docs/INSTALL.md#apple-specialists)
  only with isolated Codex homes and synthetic exports in CI. Preserve
  local edits and the CLI and UI-test paths without delegation. Report new
  Xcode exports for review. Keep the device profile separate from the
  on-demand guides and verify both profiles together.
- Keep physical device checks separate from Simulator input. Exercise
  device diagnostics with synthetic output and test resource coordination
  only in isolated roots. Keep profiles and local device IDs out of fixtures.
- Keep remote build checks opt-in. Test `remote-mac-runner` with synthetic
  checkouts and a local transport stub. Keep host names, session exports and
  build artifacts out of fixtures and packages.
- Keep [Swift version guidance](shared/swift-toolchain.md) target-specific.
  Test compiler changes in both Swift 5 and 6 modes when relevant. Record
  the exact compiler, SDK and runner used for any compatibility claim.
- Keep one `skills/<name>/SKILL.md` per distinct outcome, tool or evidence
  type. Write a precise trigger and a short path to verification. Link to
  optional references and scripts. Keep platform variants together when
  they share a workflow, as in `swiftui-view-architect` and
  `swiftui-liquid-glass-designer`. Resolve store IDs via `appstore-connect-cli`.
  Keep App Review policy checks traceable to Apple. Test local compliance
  and Analytics helpers with synthetic inputs. Never commit reports, real
  app archives, signed URLs or raw account data.
  Share repeated logic in `shared/`.
  Keep `commands/` as thin entry points.
- When adding, removing or renaming a skill, update its route, README table,
  this guide where relevant, and routing cases. Run
  `python3 scripts/sync-package.py` to refresh Cursor and pi inventories.
- Edit `plugin.json` and `mcp.json` for portable identity, version, Codex
  presentation and servers. Sync the compatibility manifests with the same
  script. Preserve `.codex-plugin/plugin.json` and the standalone public
  repository URLs. The bundled Codex marketplace in `.agents/plugins/`
  points at the package root. Keep only manifests inside `.claude-plugin/`.
- Document new host tools in `docs/INSTALL.md`, `scripts/doctor.sh` and
  `scripts/install-deps.sh`.

## Before committing

```bash
./scripts/validate-package.sh
python3 -B -m unittest discover -s scripts/tests
./scripts/doctor.sh --profile core --profile mcp --strict
```

Required tools block their workflows. Report optional gaps separately.
See [CONTRIBUTING](CONTRIBUTING.md) for installer and routing checks.
