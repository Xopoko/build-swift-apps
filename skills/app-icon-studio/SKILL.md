---
name: app-icon-studio
description: Design or repair Apple app icons, Icon Composer assets, AppIcon catalogs and macOS .icns files.
---

# App Icon Studio

Start with the requested deliverable. For a broken or missing icon, inspect
the built product, target membership and effective icon name before changing
artwork. For design work use the app's visual identity and the user's assets.
See [concept and generation guidance](references/icon-strategy-and-imagegen.md)
when new imagery is needed. Use the available design or generation tools.

For an Xcode integration issue, check [target settings](../../shared/xcode-mcp.md#files-and-settings)
and asset compiler messages in `GetBuildLog` before regenerating assets.

## Preserve the project's format

- **Icon Composer.** Inspect the existing `.icon` document and its source
  layers. Preserve layer order, materials and appearances. Preview default,
  dark, clear and tinted variants where supported. Confirm the icon name and
  target membership in Xcode. Follow [Apple's Icon Composer guide](https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer).
- **Asset catalog.** Inspect `Contents.json`, appearance variants and
  `ASSETCATALOG_COMPILER_APPICON_NAME`. Update the intended slots in place.
  Preserve single-size sets, alternative icons and other platform entries.
  For a new multi-size set use [the export checklist](references/app-icon-checklist.md#project-replacement-procedure).
- **Manually bundled Mac app.** Verify that the configured `CFBundleIconFile`
  or `CFBundleIconName` resolves to the shipped resource. Include the icon
  in the build before signing the bundle.

The macOS helper `scripts/generate_appiconset.py` exports flat PNG catalogs
or an ICNS file. Stage output in a temporary directory. Its `--replace`
option replaces an entire set and discards ungenerated variants.
For a conventional iOS base icon use square opaque 1024 px artwork without
a baked mask. Keep source layers separate for Icon Composer.

Use `scripts/preview_icon_readability.py` for an approximate small-size
check on light and dark backgrounds. For integration work, build the
affected target and inspect the resulting app and displayed icon. Distinguish
a cached previous icon from missing assets before proposing a device reinstall.
