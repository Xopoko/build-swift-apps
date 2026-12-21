# Runtime localization checks

Install the new build and confirm it is the one running. Follow
[UI verification](../../../shared/swiftui/verification.md) for the
affected screens. The audit proves packaged files, not runtime lookup.

## Language selection

1. Launch in the source language, each changed language and an unsupported
   one. Set the system or per-app language, or pass `-AppleLanguages` and
   `-AppleLocale` for a temporary run. Arguments can mask a saved choice,
   so also check a normal relaunch.
2. Check a clean install and an upgrade with a saved language. If the app
   has a picker, switch, relaunch and check screens that were already open.
3. Look for raw keys, mixed languages and unexpected source text. Trace a
   miss through the selected locale, bundle, table and key. A polished
   fallback can hide a missing key.
4. For a regional locale such as `pt-BR`, check a key that exists only in
   the parent language.

## Layout

Check the longest translations at a narrow width and large text size. Fix
clipping with wrapping and flexible layout before shortening copy or
scaling text. Inspect buttons, tabs, titles, alerts and plural forms.

## Right-to-left

Check Arabic, Hebrew or another RTL language in its actual locale. Use
leading and trailing layout. Check directional icons, gestures, swipe
actions, progress and text mixing numbers, URLs or names. Do not mirror
logos, media controls or other direction-neutral artwork.

## Accessibility

Localize accessibility labels, values and hints with the visible text.
Listen to a localized screen with VoiceOver. Check that it reads the
translated label, not a key or identifier, and that reading order follows
the RTL layout. Keep accessibility identifiers unlocalized for UI tests.

Previews and pseudolanguages expose layout defects but do not prove bundle
lookup or persistence.
