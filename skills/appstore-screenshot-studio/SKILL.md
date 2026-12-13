---
name: appstore-screenshot-studio
description: "Compose and version localized App Store panels, detect stale screenshots, regenerate one panel or render contact sheets."
---

# App Store Screenshot Studio

On the Mac set `STUDIO` to `scripts/studio.swift` in this skill. It uses
Foundation, CryptoKit, Core Text, Core Graphics and Image I/O from Xcode.
Use one private workspace per app and preserve it across revisions.

Use real app captures and concise localized captions. Confirm the supported device families against [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) before choosing a canvas.

Pair simulator capture/upload work with `appstore-screenshot-pipeline`, `appstore-screenshot-validator`, and `appstore-review-readiness`.

## Single screenshot

Inspect `sips -g hasAlpha "$PNG"` even for a Simulator capture. If asked to
remove alpha, use `xcrun swift "$STUDIO" flatten --input "$PNG" --output-dir "$OUT"`
for an opaque sRGB PNG on white with unchanged pixel dimensions. Verify
the output and edges. Skip the marketing workflow for a single conversion.

## Versioned sets

For new work scaffold once with `xcrun swift "$STUDIO" scaffold`.
Use [the composition plan](references/sets.md) for a new locale or revision.
The native `compose` command writes content hashes, style, captions and
output paths to the manifest and generates a contact sheet. Use `status`
before updating one panel. Keep the approved visual direction unless asked
to change it. Review marketing claims against the running app.

## Composite import

1. Resolve context: repo, README, onboarding, paywall, root screens, existing screenshots/listings, and brand rules. If given an App Store URL, run `xcrun swift "$STUDIO" scrape --url "$APP_STORE_URL"` to save public metadata under `.appstore-screenshots/scraped/`. Append `--dry-run` to inspect the lookup URL offline. Ask only for missing facts that change direction: app name, devices, locales, panel count.
2. Initialize:

   ```bash
   xcrun swift "$STUDIO" scaffold --output-dir .appstore-screenshots
   ```

   Work from `.appstore-screenshots/config.json`. Keep composites in `.appstore-screenshots/composites/` and final panels in a fresh directory under `.appstore-screenshots/panels/`. Existing panels are preserved.

3. Plan 3-5 install-focused benefits. Put the clearest value in panel 1. Keep captions readable in search results, concrete, truthful, localizable, and useful as standalone panels.
4. Generate or assemble visuals. Use real app screenshots when accuracy matters; use image generation only for marketing composites. Keep important text/device edges crop-safe. Do not fake store badges, download buttons, nonexistent features, or misleading UI.
5. Crop:

   ```bash
   xcrun swift "$STUDIO" crop \
     --input .appstore-screenshots/composites/iphone-en.png \
     --device iphone \
     --output-dir .appstore-screenshots/panels/iphone/en
   ```

6. Validate dimensions, file count and small thumbnails. Use final crops as artwork in the [composition plan](references/sets.md) to track revisions. For an authorized upload, use `appstore-screenshot-validator`.

## Workspace

- `.appstore-screenshots/config.json`: app, App Store URL, devices, locales, panel count, colors, benefits.
- `.appstore-screenshots/manifest.json`: revision history and any legacy inventory.
- `.appstore-screenshots/scraped/`: optional public App Store metadata.
- `.appstore-screenshots/composites/`: source composites.
- `.appstore-screenshots/panels/`: versioned panels for review.

## Presets

| Device | Composite | Panel | Key |
| --- | --- | --- | --- |
| iPhone large display | `3870x2796` | `1290x2796` | `iphone` |
| iPad | `6144x2732` | `2048x2732` | `ipad` |

These are sample canvases. They may not cover all required sizes. The helper splits a PNG into three panels from left to right, center-crops to fill and flattens transparency onto white in sRGB. For other sizes or layouts use the app asset pipeline. Inspect edge clipping and alpha before delivery.

## Quality Bar

Use real product language, high-contrast short headlines, truthful UI, meaning-based localization, and repeated crop/size validation. Do not upload until the user approves final panels or explicitly asks for automated upload.
