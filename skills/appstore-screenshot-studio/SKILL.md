---
name: appstore-screenshot-studio
description: "Compose and version localized App Store panels, detect stale screenshots, regenerate one panel or render contact sheets."
---

# App Store Screenshot Studio

On the Mac set `STUDIO` to `scripts/studio.swift` in this skill. It uses
Foundation, CryptoKit, Core Text, Core Graphics and Image I/O from Xcode.
Use one private workspace per app and preserve it across revisions.

Use real app captures and concise localized captions. Confirm the supported device families against [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) before choosing a canvas.

For missing captures use [the capture pipeline](../appstore-screenshot-pipeline/SKILL.md).
For final file checks use [screenshot validation](../appstore-screenshot-validator/SKILL.md).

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

1. Match the app, locales, display sizes, panel count and brand rules to
   the request and existing captures. For optional public listing context
   preview `xcrun swift "$STUDIO" scrape --url "$APP_STORE_URL" --dry-run`.
   The lookup uses the app ID and ignores the URL's storefront. Remove
   `--dry-run` only when a default-storefront lookup is useful.
2. Initialize a new workspace if needed.

   ```bash
   xcrun swift "$STUDIO" scaffold --output-dir .appstore-screenshots
   ```

   Work from `.appstore-screenshots/config.json`. Keep composites in `.appstore-screenshots/composites/` and final panels in a fresh directory under `.appstore-screenshots/panels/`. Existing panels are preserved.

3. Lead with a concrete benefit. Keep each caption legible in search results.
4. Show the real app in use and identify featured content requiring a
   purchase. Check overlays and crop boundaries against
   [App Review Guidelines 2.3.2 and 2.3.3](https://developer.apple.com/app-store/review/guidelines/#accurate-metadata).
5. For a three-panel composite, crop into a fresh directory.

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
| iPhone Duo outer display | `4194x2034` | `1398x2034` | `duo-outer` |
| iPhone Duo inner display | `6021x2853` | `2007x2853` | `duo-inner` |

Use the key as `device` in a plan or `--device` for `crop`. These are portrait
examples. Capture the actual [Duo display](../ios-simulator-debugger/references/environment.md#display-and-video)
for each plan. Both Duo sizes share the same ASC slot. Check the combined
count and order before uploading. Only `crop` splits a PNG into three panels
from left to right, center-crops to fill and flattens onto white in sRGB.

## Quality Bar

Use real product language, high-contrast short headlines, truthful UI, meaning-based localization, and repeated crop/size validation. Do not upload until the user approves final panels or explicitly asks for automated upload.
