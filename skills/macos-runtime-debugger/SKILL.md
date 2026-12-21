---
name: macos-runtime-debugger
description: Build, launch or debug a macOS app, inspect startup crashes, logs, login items, agent apps, privacy permissions or window visibility, or set up a reusable Run action.
---

# macOS Runtime Debugger

Work on the Mac that owns the project and app session. Use the existing
entrypoint, scheme or run action. For a reusable loop or Codex Run action,
see the [bootstrap procedure](references/run-button-bootstrap.md).

For an Xcode scheme use the [MCP launch and debugger](../../shared/xcode-runtime.md#launch-and-debugger)
when connected. Confirm the native Mac or Catalyst destination, use
`RunProject` once and match the PID to the expected window. For a binary,
custom launch flags or a CLI reproduction, follow the steps below.

1. Build the runnable macOS scheme with the project's configuration and
   destination. Locate the built app from the matching target's
   `TARGET_BUILD_DIR` and `FULL_PRODUCT_NAME` in `xcodebuild -showBuildSettings`.
   For noisy builds use the [summary helper](../../shared/build-evidence.md).
   Stop on build failure to avoid reopening a stale product.
2. Launch the selected bundle with `/usr/bin/open -n "$app_bundle"` when a
   fresh instance is appropriate. For a SwiftPM GUI,
   [stage a bundle](references/run-button-bootstrap.md#swiftpm-gui-bundle).
   Run a CLI product directly. Protect unsaved work in existing instances.
3. Match the fresh process to the built executable. For GUI checks, identify
   its window or menu bar item and [exercise the interaction](../../shared/swiftui/verification.md).
   An accepted launch request alone leaves startup unverified.

## Verify a Mac interaction

Use the project's XCUITest or an available authorized accessibility
inspector. Match the bundle, PID and exact window before input. Inspect
role, title, enabled state and identifier. A sheet, popover or menu may
be a separate accessibility surface. Open it through its actual owner,
refresh the tree, act once and verify the resulting value or focus.
Refresh references after layout changes. Avoid clicking stale coordinates
or changing Accessibility and Screen Recording permissions automatically.
A window on another Space can be present without being visible. Keep
captures scoped to the app and record a short reproduction without
including unrelated desktop content.

## Launch problems

For a missing or incompatible library, compare the shipped executable and
embedded frameworks with the [Mach-O checks](../macos-signing-inspector/references/binary-tools.md).
For early exits, inspect the crash report and unified logs filtered by
process and launch time. Attach `lldb` to the intended PID for a backtrace
when reproducible. For a running GUI without a window, check activation
policy, scene creation and [window visibility](references/helpers-and-permissions.md#visible-windows)
before changing app code. For login items, launch agents, `LSUIElement`,
entitlements and privacy denials see [helpers and permissions](references/helpers-and-permissions.md).
A registered helper is not proof that it runs.
For LLDB expression failures with a moved binary, check
[Swift modules and symbols](../../shared/swift-toolchain.md#debugging-a-copied-build).
For a CPU hotspot use [Instruments](../../shared/cpu-profiling.md).
Use `macos-telemetry-probe` to instrument a specific action.

For a build failure find the [primary compiler error](../xcode-compile-profiler/references/compiler-failures.md#find-the-primary-error).
For Xcode-side build resource issues use [Xcode build resources](../xcode-build-resources/SKILL.md).

Report the scheme/product, command, observed state or first failing step,
and any artifacts or run actions created. Apply [product verification](../../shared/verify-product.md)
before calling the app working.
