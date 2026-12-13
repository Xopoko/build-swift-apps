---
name: macos-runtime-debugger
description: Build, launch or debug a macOS app, inspect startup crashes or logs, or set up a reusable Run action.
---

# macOS Runtime Debugger

Work on the Mac that owns the project and app session. Use the existing
entrypoint, scheme or run action. For a reusable loop or Codex Run action,
see the [bootstrap procedure](references/run-button-bootstrap.md).

1. Build the runnable macOS scheme with the project's configuration and
   destination. Locate the built app from the matching target's
   `TARGET_BUILD_DIR` and `FULL_PRODUCT_NAME` in `xcodebuild -showBuildSettings`.
   For noisy builds use the [summary helper](../../shared/build-evidence.md).
   Stop on build failure to avoid reopening a stale product.
2. Launch the selected bundle with `/usr/bin/open -n "$app_bundle"` when a
   fresh instance is appropriate. For a SwiftPM GUI,
   [stage a bundle](references/run-button-bootstrap.md#swiftpm-gui-bundle).
   Run a CLI product directly. Protect unsaved work in existing instances.
3. Match the fresh process to the built executable and exercise the requested
   behavior. An accepted launch request alone leaves startup unverified.

For early exits, inspect the crash report and unified logs filtered by
process and launch time. Attach `lldb` to the intended PID for a backtrace
when reproducible. For a running GUI without a window, check activation
policy, scene creation and window visibility before changing app code.
For LLDB expression failures with a moved binary, check
[Swift modules and symbols](../../shared/swift-toolchain.md#debugging-a-copied-build).
Use `macos-telemetry-probe` to instrument a specific action.

Report the scheme/product, command, observed state or first failing step,
and any artifacts or run actions created.
