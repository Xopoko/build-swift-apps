# Figma and SwiftUI

Identify the requested direction and exact frame, variant and theme.
Use a supplied design export or an existing authorized Figma connection.
Avoid introducing a live dependency into the app.

- Design to code. Match existing components before adding a view. Map
  variable aliases, semantic colors, text styles, spacing and symbol roles
  to the app's tokens and asset catalog. Map auto-layout constraints to
  flexible stacks and native controls. Preserve Dynamic Type, safe areas,
  platform materials, accessible names and navigation behavior.
- Code to design. Inventory actual states, token sources and native
  control variants. Prepare a mapping with preview images and unmatched
  values. Only write to the specified Figma file when explicitly requested.
  Reopen and verify the affected nodes. Avoid flattening reusable components.
- Compare at matched size, scale, locale and appearance. Check dark mode,
  large text and the smallest supported window before adjusting constants.
  Report intentional platform adaptations, missing assets and remaining
  visual differences.
