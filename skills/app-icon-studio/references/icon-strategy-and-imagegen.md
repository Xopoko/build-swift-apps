# Choosing an icon concept

Use the app's existing mark, colors and purpose to identify a shape that
survives at small sizes. For a new design, compare a recognizable object
with a simplified brand mark if the choice is unclear. Retain the user's
selected direction when revising an existing icon.

Choose the deliverable before generating assets.

- **Icon Composer**. Keep the subject, background and any overlapping
  elements separable. Preserve transparent areas in foreground layers.
  Preview the assembled result in Icon Composer before adding highlights
  or shadows that the system can supply.
- **Flat iOS base image**. Request full-bleed square artwork with an
  opaque background. Leave enough space for the system mask. Supply a
  separate appearance variant only if the automatic treatment loses detail.
- **Mac bundle icon**. Check the actual silhouette at Finder and Dock
  sizes. A 1024 px master may need simplified artwork for its smallest slots.

For generated artwork describe the exact subject, its position in the
frame, foreground/background separation and palette. Exclude surrounding
device mockups and platform masks. Inspect actual dimensions and alpha
before export. A prompt alone cannot establish the file format.

Use the [readability checks](app-icon-checklist.md) to choose revisions.
A lost silhouette calls for more contrast or fewer overlapping shapes.
For a crowded edge compare against the masked preview first.

See Apple's [app icon guidelines](https://developer.apple.com/design/human-interface-guidelines/app-icons)
and [Icon Composer workflow](https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer).
