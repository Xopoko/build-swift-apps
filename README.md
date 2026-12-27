<p align="center">
  <img src="assets/build-swift-apps-small.png" width="104" alt="Build Swift Apps icon">
</p>

<h1 align="center">Build Swift Apps</h1>

<p align="center">
  <strong>Build, debug, and ship Swift apps with your coding agent.</strong>
</p>

<p align="center">
  <a href="https://github.com/Xopoko/build-swift-apps/actions/workflows/ci.yml"><img src="https://github.com/Xopoko/build-swift-apps/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
</p>

Build Swift Apps gives Codex, Claude Code, Cursor and pi 70 skills for Swift
development on Apple platforms. Ask for a result in your own words or name
a specialist. The same package works with Xcode, SwiftPM and Tuist.

## What it does

- Create apps and edit targets with Xcode's `xcodeproj` CLI. Inspect both
  `project.pbxproj` and `project.xcproj`. Keep using existing generators
  when their manifests own the project.
- Compare the Swift compilers used by Xcode, SwiftPM and CI. Migrate
  targets to Swift 6 while preserving compatibility with existing clients.
- Fix Swift isolation errors, reproduce actor races and write Swift Testing
  or XCTest regression tests.
- Check taps, typing and scrolling with Apple's
  [device-interaction skill](docs/INSTALL.md#apple-device-interaction).
- For real iPhone app tests, game sessions and performance measurements,
  account for device settings such as the Metal overlay, simulated packet
  loss and forced relaunches. The guide works without opening Settings.
- Load [ten on-demand Xcode guides](docs/INSTALL.md#apple-specialists)
  for SwiftUI, document apps, resizing, App Intents, Instruments, test
  migration, security settings and C bounds safety. Together with device
  input these cover all 11 skills exported by Xcode 27.2. Apple content
  stays outside the package. Without those guides use the local workflows
  and the active SDK.
- Inspect Simulator logs, record a specific display, run UI tests or
  render SwiftUI previews. Check live resizing on iPhone Duo.
- Implement and test StoreKit purchases and on-device Foundation Models
  features, including fallback behavior.
- Refactor SwiftUI and AppKit code, stabilize UI tests, and investigate CPU,
  memory, or rendering problems.
- Measure clean and incremental builds before changing Xcode settings or the
  SwiftPM dependency graph.
- Check signing and notarization, validate App Store exports, and work with
  TestFlight and App Store Connect.

## Install

Start with Xcode on a Mac. Builds, Simulator, Instruments and screenshot
processing work without Node.js or an MCP server. See [optional tool
profiles](docs/INSTALL.md) for integrations. From Windows or Linux, run
those steps on a Mac over SSH or through an existing remote connection.
Source review and portable helpers can run wherever their dependencies
are available. [Host setup](docs/INSTALL.md#execution-host)

Paste this into your coding agent for guided setup.

```text
Install Build Swift Apps from https://github.com/Xopoko/build-swift-apps.
Follow the installation guide for this agent, run the doctor checks, and
report the installed plugin and any missing dependencies.
```

### Codex

With a current Codex CLI, install from a clean checkout or an extracted
release directory. Run these commands inside the plugin root.

```bash
codex plugin marketplace add "$PWD"
codex plugin add build-swift-apps@build-swift-apps --json
./scripts/doctor.sh --profile core --profile mcp --strict
```

Open a new chat. Existing `build-swift-apps@local` users can keep their
[personal marketplace and update in place](docs/INSTALL.md#updating).
Use one install source to avoid duplicate skills.

### Claude Code

```text
/plugin marketplace add Xopoko/build-swift-apps
/plugin install build-swift-apps@build-swift-apps
/reload-plugins
```

For Cursor, pi, manual installs, and optional tools, see the
[installation guide](docs/INSTALL.md).

## Use it

Open your Swift project in the agent and ask for an outcome. The
`build-swift-apps` router points the agent to the relevant skill. You can also
name the skill in your prompt. In Claude Code, call a skill with
`/build-swift-apps:<skill-name>`.

With [Xcode MCP configured](docs/INSTALL.md#mcp-servers), the skills use
the matching workspace for project edits, diagnostics, previews, tests
and debugging. They keep the project's own commands for CI and release
builds. See [workspace selection](shared/xcode-mcp.md) and
[runtime checks](shared/xcode-runtime.md).

> Run this app on the selected iOS Simulator. Check that the home screen
> appears and summarize any launch errors.

> On the booted Simulator, type a search term, open the first result and
> verify the detail view. Keep the existing installation and app state.

> Find out why Xcode is waiting for my connected iPhone. Check its
> connection without installing or launching anything.

> Two builds are waiting on the same database. Identify the conflicting
> paths and preserve the existing cache.

> [Localize the app](skills/swift-localization/SKILL.md) into German and Arabic.
> Check fallback, clipped buttons and right-to-left layout after relaunch.

> In Xcode, run just the failing Swift Testing case from the active plan.
> Verify the case actually passed and leave the other workspaces alone.

> Use [remote-mac-runner](skills/remote-mac-runner/SKILL.md) to compare the
> changed files with the Mac checkout before testing the scheme over SSH.

> Use `xcode-build-strategist` to measure clean and incremental builds.
> Recommend changes based on the timing data.

> Use `swift-migration` to explain why our package builds on Swift 6.4.3
> but fails under Xcode. Keep the current deployment minimum.

The [Swift 6 guide](shared/swift-toolchain.md) separates compiler builds,
language modes, package tools versions and deployment targets. From the
plugin directory, compare PATH and Xcode using
`python3 shared/swift_toolchain.py`. For [release-specific checks](skills/swift-migration/references/versions.md)
choose the features supported by the actual target.

### Run a focused check

The [router](skills/build-swift-apps/SKILL.md) lists commands for common
checks. Set `PLUGIN_ROOT` to the absolute plugin directory and run
[apple.py](shared/apple.py) from your project. It calls one bundled helper,
keeps your working directory and returns the helper's exit code.

```bash
python3 "$PLUGIN_ROOT/shared/apple.py" compare Current.xcresult --baseline Before.xcresult --finished
python3 "$PLUGIN_ROOT/shared/apple.py" product Build.app Installed.app --resource fr.lproj/Localizable.strings
python3 "$PLUGIN_ROOT/shared/apple.py" frames scroll.json --json-path display.intervals --unit ms --budget 16.67
```

Only use `--finished` once the writer has exited. Use `--help` to list
commands or `COMMAND --help` for options. Result, bundle and localization
checks default to concise JSON. Use `--full` before the command to expand
truncated lists, hashes or diagnostics. Keep reports and exports private.
The individual scripts still provide their full reports by default.

For large logs, run the [build summary helper](shared/build-evidence.md)
from the app's working directory.

```bash
python3 "$PLUGIN_ROOT/shared/build_summary.py" -- swift test --filter SearchTests
```

The JSON result includes the command exit code, observed test summaries,
diagnostics and a private raw log path. A filter that matched no tests is
inconclusive even if the command exited successfully.

When you want a focused SwiftPM test followed by a specific suite, run both
in one invocation. A skipped, failed or unmatched focus stops the sequence.

```bash
python3 "$PLUGIN_ROOT/shared/test_plan.py" swiftpm --focus 'CartTests/testTotal' --suite CartTests
```

[Guarded test runs](shared/test-plans.md) also support Xcode tests and
result bundle verification. For selected tests they check each requested
identifier in the executed tree. They use the decision reuse approach from
[HarnessMM](https://github.com/microsoft/HarnessMinusMinus) locally.
No model API key or additional service is needed.

For runs outside this helper, [inspect an existing result bundle](shared/build-evidence.md#result-bundles)
or [check the installed product](shared/verify-product.md) before repeating work.

Use [Time Profiler](shared/cpu-profiling.md) for a CPU sample without
changing the app. The [preview launcher](skills/ios-simulator-browser/SKILL.md#swiftui-preview-workflow)
runs previews from SwiftUI packages in iOS Simulator.

## Included skills

<details>
<summary>Browse every skill</summary>

### Build, run, debug, and test

| Skill | Purpose |
| --- | --- |
| `build-swift-apps` | Route broad or ambiguous Swift and Apple-platform work to the right focused skill. |
| `swift-migration` | Upgrade Swift, compare Xcode and CI toolchains and migrate language modes per target. |
| `swift-concurrency` | Fix isolation and Sendable diagnostics, actor reentrancy, task cancellation and data races. |
| `swift-localization` | Audit translations, format arguments, packaged resources and runtime fallback. |
| `swift-testing` | Write deterministic unit tests, migrate XCTest cases and verify that the intended tests ran. |
| `remote-mac-runner` | Check selected files in a Mac checkout and run SwiftPM or Xcode over configured SSH. |
| `xcode-project-editor` | Create native projects, edit targets, configure hardening or C bounds safety, and convert the project format. |
| `macos-runtime-debugger` | Build, launch, log, and debug local macOS apps and desktop executables. |
| `macos-swiftpm-runner` | Build, run, and test SwiftPM-first macOS packages and command-line tools. |
| `macos-test-diagnoser` | Triage failing Xcode or SwiftPM test runs and separate real regressions from setup issues. |
| `xcode-ui-test-stabilizer` | Create, stabilize, and run Xcode UI tests with focused failure evidence. |
| `macos-telemetry-probe` | Add lightweight `Logger` instrumentation and verify events through runtime logs. |

### iOS devices, Simulator, profiling, and runtime evidence

| Skill | Purpose |
| --- | --- |
| `ios-simulator-browser` | Render Xcode previews or opt into browser mirroring and package hot reload. |
| `ios-device-debugger` | Diagnose physical iPhone and iPad connections, Developer Mode, installation and launch. |
| `iphone-developer-settings` | Recover pending changes before iPhone tests, apply and restore relevant temporary settings, or inspect Developer controls on request. |
| `apple-performance-benchmark` | Compare workloads, frame intervals, power and thermal conditions on hardware. |
| `ios-simulator-debugger` | Build and debug Simulator apps, inspect UI state and verify interactions with Apple's device-interaction skill. |
| `ios-ettrace-profiler` | Capture and interpret symbolicated ETTrace profiles for iOS simulator flows. |
| `ios-memgraph-inspector` | Capture, inspect, and compare simulator memory graphs with `leaks` evidence. |
| `swiftui-performance-inspector` | Diagnose hangs, hitches and repeated SwiftUI updates from source or Instruments traces with optional xctrace analysis. |

### SwiftUI, AppKit, and product UI

| Skill | Purpose |
| --- | --- |
| `storekit-purchases` | Build and test StoreKit purchases, subscription access, refunds and restore. |
| `apple-foundation-models` | Implement guided local generation, streaming and tool calling with availability fallbacks. |
| `ios-swiftui-architect` | Build iOS SwiftUI screens and document apps with navigation, layout, state, forms and sheets. |
| `macos-swiftui-architect` | Build macOS SwiftUI scenes, document apps, commands, toolbars, settings and menu bar extras. |
| `swiftui-view-architect` | Split SwiftUI views and Mac window roots while keeping state and focus intact. |
| `macos-appkit-bridge` | Bridge SwiftUI to AppKit only where native macOS behavior needs it. |
| `macos-window-architect` | Tune macOS 15+ SwiftUI windows, placement, restoration, and scene behavior. |
| `ios-intents-architect` | Design App Intents, entities, queries, and shortcuts for Siri, Spotlight, widgets, and controls. |
| `swiftui-liquid-glass-designer` | Implement and review Liquid Glass across iOS, iPadOS and macOS, with older OS fallbacks. |

### Xcode build performance

| Skill | Purpose |
| --- | --- |
| `xcode-build-strategist` | Identify what delays Xcode builds and measure the impact of requested changes. |
| `xcode-build-resources` | Locate DerivedData, coordinate concurrent builds and isolate temporary outputs. |
| `xcode-build-baseline` | Produce repeatable clean and incremental Xcode build baselines with artifacts. |
| `xcode-compile-profiler` | Find Swift compile and type-checking hotspots with compiler diagnostics. |
| `xcode-project-auditor` | Audit security and build settings, schemes, target dependencies and script phases. |
| `swiftpm-build-inspector` | Check package API compatibility with existing clients, dependency graphs, plugins, pins and module variants. |
| `xcode-build-tuner` | Apply approved build optimizations and re-benchmark to prove impact. |

### Release, signing, and distribution

| Skill | Purpose |
| --- | --- |
| `macos-signing-inspector` | Diagnose existing macOS app signing, entitlements, sandboxing, hardened runtime, Gatekeeper, and trust-policy issues. |
| `macos-notarization-packager` | Prepare or diagnose Developer ID distribution artifacts, bundle structure, and notarization readiness. |
| `appstore-release-director` | Orchestrate an end-to-end iOS App Store release from local repo state through App Store Connect review readiness. |
| `app-icon-studio` | Design and verify Icon Composer assets, AppIcon catalogs and macOS .icns files. |
| `appstore-screenshot-studio` | Compose and version localized panels, track changed captures and render contact sheets. |

### App Store Connect

| Skill | Purpose |
| --- | --- |
| `appstore-compliance-auditor` | [Audit release artifacts](skills/appstore-compliance-auditor/SKILL.md), privacy, accessibility and reviewer journeys. |
| `appstore-analytics-reports` | [Verify Analytics reports](skills/appstore-analytics-reports/SKILL.md) and interpret acquisition, conversion and engagement. |
| `appstore-in-app-events` | [Prepare App Store events](skills/appstore-in-app-events/SKILL.md), verify deep links and manage review. |

The local compliance scan and Analytics segment verifier use Python 3.9+
with no extra packages. Keep reports outside the checkout. Local findings
alone cannot establish App Review readiness.

For field issues use [Xcode crash and performance reports](skills/appstore-crash-insights/SKILL.md#xcode-field-reports)
when available. Use TestFlight for build-specific feedback.

Archive and export locally with `xcodebuild`, capture with Simulator or
XCUITest, and notarize with `notarytool`. For App Store Connect API
workflows such as TestFlight, pricing and metadata sync, use the optional
[`asc` CLI](https://github.com/rorkai/App-Store-Connect-CLI).

Skills: `appstore-connect-cli`, `appstore-archive-uploader`,
`appstore-build-monitor`, `appstore-testflight-coordinator`, `appstore-release-planner`,
`appstore-review-readiness`, `appstore-metadata-sync`, `appstore-metadata-localizer`,
`appstore-release-notes-writer`, `appstore-aso-auditor`, `appstore-screenshot-validator`,
`appstore-screenshot-pipeline`, `appstore-signing-setup`, `appstore-notary-runner`,
`appstore-record-creator`, `appstore-ads-operator`, `appstore-pricing-planner`,
`appstore-subscription-localizer`, `appstore-revenuecat-sync`,
`appstore-crash-insights`, `appstore-workflow-runner`.

### Tuist and generated projects

| Skill | Purpose |
| --- | --- |
| `tuist-migration-planner` | Move an existing Xcode project toward a Tuist-generated workspace. |
| `tuist-workspace-navigator` | Work effectively in Tuist-generated Xcode workspaces. |
| `tuist-generation-doctor` | Reproduce and triage generation or post-generation build failures. |
| `tuist-flaky-test-stabilizer` | Use Tuist test insights to investigate and fix flaky test cases. |

### Community research

| Skill | Purpose |
| --- | --- |
| `apple-dev-research` | Search Apple Dev Search for Swift, SwiftUI, Xcode, iOS, and macOS community writing. |

</details>

## Develop from source

The plugin runs directly from its source files. On macOS or Linux, clone the
repository and run these checks in Bash with Python 3 installed.

```bash
git clone https://github.com/Xopoko/build-swift-apps.git
cd build-swift-apps
./scripts/validate-package.sh
python3 -B -m unittest discover -s scripts/tests
bash scripts/tests/test-doctor.sh
bash scripts/tests/test-install-deps.sh
bash scripts/tests/test-install-local-plugin.sh
```

On Windows, use WSL for the Bash checks. Run the portable tests from a native
terminal with `python -B -m unittest discover -s scripts/tests`.

On a Mac with Xcode, check the development environment as well.

```bash
./scripts/doctor.sh --profile core --profile mcp --strict
```

| Path | Contents |
| --- | --- |
| [`skills/`](skills/) | Each workflow's `SKILL.md`, with any scripts or references specific to it. |
| [`shared/`](shared/) and [`commands/`](commands/) | Reusable helpers and short agent entry points. |
| [`plugin.json`](plugin.json) and [`mcp.json`](mcp.json) | Portable package metadata and empty server configuration. Run `python3 scripts/sync-package.py` to refresh compatibility manifests. |
| [`scripts/`](scripts/) and [`docs/`](docs/) | Installers, checks, tests, and setup guides. |

[Contribution guide](CONTRIBUTING.md) and [changelog](CHANGELOG.md).

## Privacy

Build, test, and Simulator tools run on the configured host. Installing or
updating tools may download dependencies. Apple documentation lookups through
an optional hosted server send queries to that service. The plugin starts
no MCP servers. Enable [Xcode's bridge](docs/INSTALL.md#mcp-servers) in
your client if needed. The community article
search helper sends search terms to Apple Dev Search. App
Store workflows can send archives and metadata to Apple through the configured
`asc` CLI. Your agent's settings govern how it handles project context.

Report vulnerabilities through the [private reporting instructions](SECURITY.md).

## License

[MIT license](LICENSE) and [third-party notices](NOTICE).
