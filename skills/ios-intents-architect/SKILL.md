---
name: ios-intents-architect
description: Expose iOS App Intents, entities and App Shortcuts to Siri, Shortcuts, Spotlight, widgets or controls.
---

# iOS Intents Architect

Start from the requested action, caller, deployment minimum and domain
service. Pick the [Apple guide](../../shared/apple-skills.md) for the
question. Use `app-intents-specialist` for queries or discovery and
`app-intents-whats-new-27` for SDK 26/27 execution modes, schemas and
App Intents Testing.
Without those guides or for older targets see [templates](references/code-templates.md).

Trace the [calling surface and process](references/system-surfaces.md).
Compare app and extension membership with [Xcode](../../shared/xcode-mcp.md#files-and-settings).
Resolve stable IDs in the active account. Recheck access, confirmation
and authentication before writes. Prevent duplicate delivery on retry
and propagate failures to the caller.

Build affected targets and check App Intents metadata extraction in the
build log. Exercise the intended surface and a denied or missing record.
For UI handoff verify one route on both cold and warm launch. Report
untested surfaces separately.
