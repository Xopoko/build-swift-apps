---
name: swiftui-view-architect
description: Translate Figma designs and refactor SwiftUI views and macOS window roots while preserving state, focus, commands and behavior.
---

# SwiftUI View Architect

For a [Figma handoff](references/design.md) preserve tokens and component
variants. For API choices consult the relevant [Apple SwiftUI guide](../../shared/apple-skills.md)
within the target's deployment minimum.

Before extraction, identify the [owner of the draft](../../shared/swiftui/state-ownership.md),
focus, actions and [view tasks](../../shared/swiftui/async-state.md).
Keep their lifetimes stable through branch and row changes. Extract a
section with only the inputs and callbacks it consumes.

Compare the same [preview](../../shared/xcode-runtime.md#preview), then
[replay](../../shared/swiftui/verification.md) a parent refresh while
editing. Check text, focus, selection and navigation after the update.

## Mac windows and commands

Preserve scene boundaries, toolbar placement, focused values and AppKit
delegate lifetimes. Open two different records, switch focus, invoke the
shortcut and close one window. Verify the affected record and surviving
draft. For new scenes use [macOS SwiftUI](../macos-swiftui-architect/SKILL.md).
