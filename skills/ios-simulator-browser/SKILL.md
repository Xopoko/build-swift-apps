---
name: ios-simulator-browser
description: Render SwiftUI previews using Xcode, mirror Simulator in a browser or hot reload a package preview.
---

# iOS Simulator Browser

## Native previews

Use [`RenderPreview`](../../shared/xcode-runtime.md#preview) in the intended
scheme when available. Check the snapshot against the requested variant
and destination. Otherwise render the relevant `#Preview` in Xcode's canvas.
A preview does not exercise launch or persistence. For live device input
use [device interaction](../../shared/xcode-runtime.md#device-input) or Simulator.
Stop here when this answers the request.

## Optional browser tools

For a single screenshot, headless inspection or launch logs use
[iOS Simulator Debugger](../ios-simulator-debugger/SKILL.md). For an interactive
mirror use an Apple silicon Mac with Xcode, a compatible Node runtime and an
available browser. A remote Mac needs a working route to its loopback URL.

For recording, multi-display devices or iPhone Duo use
[native screen selection](../ios-simulator-debugger/references/environment.md#display-and-video)
and test poses in Device Hub first. If an interactive mirror is requested,
check the installed helper's version and supported display controls.
After a transition match the active display, app and input coordinates
again. A static mirror cannot verify folding behavior.

## Browser Workflow

Use the selected simulator UDID from the launch or `xcrun simctl list devices`.
Set `SIM` to that UDID. Start the server in a tracked foreground terminal.

```bash
npx --yes serve-sim@0.1.50 "${SIM:?Set the target UDID}"
```

Open the printed local preview URL. Verify a live frame of the expected app.
Keep the stream local. A mirror exposes the display, logs and input control.
Do not enable tunnels or host command execution for a local preview.

Keep the process alive while the user is interacting. At teardown stop only
your own process. If its helper survived, confirm ownership before using
`npx --yes serve-sim@0.1.50 --kill "${SIM:?Set the target UDID}"`. Other sessions may share the UDID.

On Xcode 27, keyboard input may require Device Hub with the simulator window
in front. Check [serve-sim prerequisites](https://github.com/EvanBacon/serve-sim)
before changing permissions. A still frame from `simctl io` is a fallback
for visual inspection if streaming fails.

## SwiftUI Preview Workflow

Use the launcher for `PreviewProvider` or `#Preview` in a regular target
exported by an automatic or static library. Dynamic-only products cannot
hot reload. The launcher creates an external host project with a pinned
SnapshotPreviews dependency. Keep the app's project and manifest intact.
The host and reload library must agree on their C symbols. The template
uses `@c` with Swift 6.3+ and keeps its earlier spelling for older
compilers. Rebuild both sides after changing the [toolchain](../../shared/swift-toolchain.md).

Set `PLUGIN_ROOT` to the installed plugin directory. Run on the Simulator Mac.

```bash
node "$PLUGIN_ROOT/skills/ios-simulator-browser/scripts/swiftui-preview-browser.mjs" \
  /absolute/path/to/Package.swift --package-target "<target>" --device "$SIM"
```

Pass `--preview-filter '<regex>'` for selected names or identifiers. The
ready message confirms the host is running. Check that the intended preview
has appeared in the mirror before capturing it. For a hot reload, confirm
the watcher reported a reload in the same process and [compare the same
variant](../../shared/swiftui/verification.md). Stop the watcher when done.
