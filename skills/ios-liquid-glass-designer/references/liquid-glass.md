# Liquid Glass on iPhone and iPad

Use the [shared custom glass examples](../../../shared/swiftui/liquid-glass.md)
for modifier order, groups, transitions and control semantics.

- Check native navigation and tab bars before adding a custom floating
  button. Keep important actions reachable while bars minimize on scroll.
- For an extra row of controls above scroll content, consider
  `.safeAreaBar(edge: .top)` on iOS 26+. Keep earlier systems usable with a
  safe area inset and a standard background.
- Check wide and compact layouts, the software keyboard, large text and
  VoiceOver focus as controls expand or collapse. Make sure a hidden
  control cannot still intercept taps.
- Keep a visible fallback for older systems. Verify the effect on the
  supported OS and underlying functionality on the fallback OS independently.

See [Landmarks](https://developer.apple.com/documentation/swiftui/landmarks-building-an-app-with-liquid-glass)
for an example of native materials across screen sizes.
