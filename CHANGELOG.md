# Changelog

## 0.16.2

- Record Instruments traces with `apple.py record`. Run an optional
  `~/.local/bin/xctrace-record` or `xcrun xctrace record` with a private
  TMPDIR, wait for it to finish and remove that directory on exit.

## 0.16.1

- Distinguish physical run destinations from Device Interaction targets.
  Keep the requested device and use its launch or UI test workflow when
  the interaction tool offers only simulators.

## 0.16.0

- Wrap a physical iPhone test in temporary Developer settings. Verify each
  allowed switch before testing and again after restoring its original value.
  Recover interrupted runs with a separate supervisor and a private
  per-device journal. Keep ordinary inspection read-only.

## 0.15.1

- Consult the iPhone settings guide during real-device playtests, app
  verification, UI testing and profiling. Route device symptoms to the
  relevant controls without requiring the menu name or opening Settings.

## 0.15.0

- Inspect the Developer pane on a physical iPhone over Wi-Fi using
  `apple.py developer-settings`. Add a read-only XCUITest workflow,
  a map of Developer controls and a guide to device-specific side effects.

## 0.14.3

- Include issue types and related build errors in short result summaries
  to avoid loading build logs for routine diagnostics.
- Explain attachment paths and when nested build locks apply.

## 0.14.2

- Stop once a focused check answers the question. Use private copies
  for extra xcresulttool queries because read operations can create
  a database in the original result bundle.
- Distinguish physical device probes from limited test doubles.

## 0.14.1

- Put runnable commands in the router. Use `shared/apple.py` to call
  one existing helper without searching the package or changing directories.
- Add concise result, product and localization reports. Keep failure
  status, incomplete evidence, counts and omitted items visible.
- Read frame samples from nested JSON arrays or validate one number per
  line for CI. Keep units, timestamp conversion and sample counts explicit.

## 0.14.0

- Inspect physical iOS devices, diagnose Simulator readiness and compare
  installed code and resources with the expected product.
- Locate competing Xcode and SwiftPM builds, coordinate access to build
  directories and isolate disposable runs. Inspect SDK and runtime selection
  without changing the active Xcode.
- Read completed test bundles from existing runners, including failed tests.
  Compare executed cases and metrics and export verified attachments.
- Compare hardware performance and frame intervals with Instruments.
  Audit app localizations against packaged resources.
- Refine Xcode tool selection, compiler diagnostics, API availability,
  SwiftPM resolution and macOS helper and permission checks.

## 0.13.3

- Verify selected Xcode tests against executed cases in the result bundle.
  Repeat `--only` for multiple selectors and use `--expect-argument` for
  specific parameter labels. Incomplete selections return status `unknown`.
- Exercise Swift 5 callback delivery to a Swift 6 client and source
  compatibility after a Swift package adds an overload. Clarify Xcode
  project format support, build comparisons and Foundation Models sessions.
- Compare UI changes in matching states and check document moves and undo.
  Keep project creation, signing maintenance and distribution examples
  available on demand.
- Validate more privacy manifest errors, add both iPhone Duo screenshot
  sizes and separate local release checks, review replies and submissions.

## 0.13.2

- Shorten App Intents, SwiftUI refactoring and performance, and Simulator
  guidance. Use optional Apple references only for the requested subtask.
  Keep local examples, deployment checks and non-MCP alternatives.
- Inspect Instruments tracks with `toc` and `show` when available. Scope
  hang triage to compatible recordings and keep the XML fallback.
  Consolidate duplicate hang and SwiftUI recording advice.
- Exercise the shipped trace commands with a local stub. Test delayed
  callback delivery in Swift 5 and 6 language modes, including a control
  that detects an early return from `confirmation`.

## 0.13.1

- Support all 11 Xcode 27.2 skills across the two opt-in Apple profiles.
  Add on-demand routes for SwiftUI document apps, Xcode security settings
  and C bounds safety. Separate read-only audits from changes. Clarify
  offline package inspection and release readiness decisions.
- Handle multiline Xcode metadata and extra fields while preserving
  existing receipts and local edits. Report new exports without installing
  them. Check the device skill against Xcode when both profiles are selected.

## 0.13.0

- Add StoreKit purchases and Apple Foundation Models workflows with
  SDK-checked examples. The package now includes 65 skills.
- Install seven optional Apple specialists from active Xcode on request.
  Check content and Xcode version before updating and preserve local edits.
- Verify Simulator controls, temporary appearance changes, iPhone Duo
  displays, video capture, adaptive layouts and Mac accessibility actions.
- Compose localized screenshot sets in Swift with per-panel history,
  input and output checksums, targeted revisions and contact sheets.
- Compare benchmark measurements offline and flag incompatible inputs.
  Expand testing, persistence, Figma handoff and UX review guidance.

## 0.12.0

- Audit packaged privacy manifests, compare app and export plists, and
  check reviewer journeys and accessibility claims against Apple guidance.
- Verify Analytics report segments before interpreting store metrics.
  Add In-App Event planning, localization, media and review workflows.
- Improve submission diagnostics, rejection handling, review monitoring,
  Ad Hoc distribution, iPad screenshot checks and XCTest accessibility audits.
- Add offline regression tests and routing cases for 63 skills.

## 0.11.0

- Use Apple's external `device-interaction` skill for interactive Simulator
  verification. Separate installed-app inspection from fresh builds.
- Retire `ios-rocketsim-operator` and the MobileBuildMCP instructions.
  Use `ios-simulator-debugger` for live input and inspection.
- Add an explicit `device-interaction` profile to install the Codex user
  skill from the selected Xcode. Keep AXe only for explicitly selected
  `asc-capture` workflows. Neither profile is included in `--all`.

## 0.10.0

- Use an existing Apple Xcode MCP connection for workspace discovery,
  template creation, target settings, diagnostics and interactive builds.
  Keep CLI and CI workflows available without a server.
- Run selected tests by the identifiers returned for the active plan.
  Check the actual results and use the matching result bundle when needed.
- Connect SwiftUI previews, device checks, console logs and LLDB to the
  selected app. Separate Apple field diagnostics from TestFlight feedback.
- Document scoped connection checks, optional Apple skill requirements
  and how to preserve other workspaces, devices and running sessions.

## 0.9.0

- Prefer Xcode, SwiftPM, Simulator, XCUITest and Instruments. Add
  `xcode-project-editor` for native project creation, editing and conversion.
  Preserve existing generator workflows.
- Read both Xcode project formats in the SwiftPM branch inspector. Remote tag
  checks now require `--check-tags`.
- Stop launching MobileBuildMCP automatically. The `mcp` profile checks for
  Xcode's optional bridge. See [setup](docs/INSTALL.md#mcp-servers) for either integration.
- Replace Screenshot Studio's Node scripts and sharp with `xcrun swift studio.swift`
  and the `scaffold`, `scrape`, `flatten` and `crop` subcommands. Use a fresh output directory.
  The installer no longer writes to other plugin caches.
- Move Node.js, AXe capture plans and ETTrace to explicit `browser`, `asc-capture`
  and `ettrace` profiles. Use Xcode archive/export and `notarytool` directly.

## 0.8.0

- Add `remote-mac-runner` for builds from a second computer. Compare
  selected inputs and run a command or guarded test plan in one SSH session.
  Keep raw logs on the Mac. Add the optional `remote` client profile.
- Detect interrupted runs and conflicting build output even when a log
  filter returns zero. Explain what each compiler check establishes.
- Verify SwiftUI fixes on the affected build, screen and window. Distinguish
  rendering, input, transitions and persisted state.

## 0.7.0

- Consolidate 64 skills into 59. Update explicit calls to
  `macos-view-architect` to use `swiftui-view-architect`. Both
  `ios-liquid-glass-designer` and `macos-liquid-glass-designer` move
  to `swiftui-liquid-glass-designer`. For `appstore-id-resolver` use
  `appstore-connect-cli`.
- Retire `apple-firmware-inspector` and `appstore-wall-publisher`.
  Remove the associated `firmware` and `github` profiles from doctor and
  install-deps. Existing installations of ipsw and gh are unaffected.
- Correct SwiftUI examples and type-check them at their deployment minima.
  Update App Intents, icons, Tuist dependency handling and build profiling.
- Verify build processing before beta distribution. Refresh App Store
  review, pricing and RevenueCat workflows and distinguish local previews
  from remote changes.
- Add native CPU sampling guidance, recognize the installed RocketSim CLI,
  and check symbols for split debug builds. Reject incomplete memory reports.
- Test routing for all 58 specialists and detect unlinked reference guides.

## 0.6.0

- Add Swift 6 migration guidance through 6.4.3 and a toolchain probe
  for PATH, Xcode and SwiftPM target settings. Route 63 specialists.
- Cover default actor isolation, upcoming features and async cleanup.
  Use Swift 6.3 C exports in preview reloads with an older compiler fallback.
- Update Swift Build profiling and package workflows. Account for multiple
  test products, cancelled tests and XCTest interoperability warnings.

## 0.5.0

- Apply HarnessMM guarded decision reuse to SwiftPM focus and suite runs
  and Xcode testing with result bundle verification. Store exact commands
  and results in a private trace. Stop on inconclusive evidence.
- Recognize skipped tests, split Xcode build markers and empty filters.
  Add native Swift fixtures and optional offline replay against Microsoft's
  reference controller.

## 0.4.0

- Add Swift concurrency and Swift Testing workflows. Route 62 specialists
  through one entry point with separate build and release guides.
- Ship portable Agent Plugins manifests and a local Codex marketplace.
  Synchronize compatibility manifests from the root metadata and skill tree.
- Switch to MobileBuildMCP 2.7.1 with native command fallbacks. Configure
  hosted documentation search and the Xcode bridge separately if needed.
- Preserve build and test diagnostics in local logs with bounded JSON output.
  Support standalone Swift packages in Xcode benchmarks and compile profiles.
- Update SwiftUI, App Intents, window, icon and Simulator examples.
  Type-check selected examples against Apple SDKs in the macOS test suite.
- Separate App Store checks from live actions. Compare archive and IPA
  declarations. Export options now default to Apple Distribution, support
  per-target profiles and refuse to overwrite an existing plist.
- Update Screenshot Studio to sharp 0.35.6 and pin serve-sim to 0.1.50.
  See [host requirements](docs/INSTALL.md) before updating.

## 0.3.15

- Package 61 Swift and Apple-platform skills for Codex, Claude Code, Cursor,
  pi, and manual installations.
- Cover Xcode builds, SwiftUI and AppKit, simulator debugging, profiling,
  signing and notarization, and App Store Connect workflows.
- Share common build-performance tooling and remove redundant workflow
  templates and audit scripts.
- Report failures in Xcode benchmarks and App Store preflight checks, and
  check that expected exports are created.
- Add package checks for macOS, Linux, and Windows, contribution and security
  guidance, and issue and pull request templates.
