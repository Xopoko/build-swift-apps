---
name: ios-swiftui-architect
description: Build or fix iPhone and iPad SwiftUI screens, document apps, navigation, sheets, forms and adaptive layouts. Review iOS user journeys and iPhone Duo transitions.
---

# iOS SwiftUI Architect

For DocumentGroup, migration or autosave use [SwiftUI documents](../../shared/apple-skills.md#swiftui-documents).
For a design review trace [one journey](../../shared/swiftui/ux-review.md).
For iPhone Duo, Split View or live resizing use the [adaptive matrix](../../shared/swiftui/adaptive.md).
For rendering or SDK 27 adoption consult the relevant
[Apple SwiftUI specialist](../../shared/apple-skills.md).

Start at the feature's presenting view. Check the target's deployment minimum,
SDK and a nearby screen. Keep working conventions and change the smallest
subtree that owns the requested behavior.

- Identify what persists across pushes, tab switches or scene changes. Keep
  one owner per value and stable IDs per record. See [state and identity](../../shared/swiftui/state-ownership.md)
  when ownership is unclear.
- Bind navigation paths only where programmatic routing or restoration needs
  them. Use item-driven sheets for a selected model and a Boolean for simple
  presentation. Keep mutually exclusive choices in one optional destination.
- Use native controls with accessible names and adaptable text. Keep actions
  reachable in narrow layouts, with the keyboard up and at large text sizes.
- Use [view-owned tasks](../../shared/swiftui/async-state.md) for cancelable
  loads. Separate loading, empty, loaded and failed states where they differ.

Open only the relevant example for [new app wiring](references/app-wiring.md),
[stack history](references/navigationstack.md), [adaptive columns](references/split-views.md),
[previews](references/previews.md) or [other components](references/components-index.md).

For static variants, use [`RenderPreview`](../../shared/xcode-runtime.md#preview)
with the intended device and locale. For a tap or keyboard regression
replay the transition on the [running device](../../shared/xcode-runtime.md#device-input).

[Verify the change](../../shared/swiftui/verification.md) in the affected
app. Replay the gesture or tap with the reported keyboard and size class.
Check one likely regression, such as returning from detail or rotating
mid-edit. Report any unverified device behavior.
