---
name: appstore-screenshot-studio
description: "Design, translate or crop App Store marketing panels from real app captures in .appstore-screenshots."
---

# App Store Screenshot Studio

Use the Node scripts in this skill directory. Only the crop step needs `sharp`. Use macOS for simulator capture or `sips`.

Use real app captures and concise localized captions. Confirm the supported device families against [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) before choosing a canvas.

Pair simulator capture/upload work with `appstore-screenshot-pipeline`, `appstore-screenshot-validator`, and `appstore-review-readiness`.

## Workflow

1. Resolve context: repo, README, onboarding, paywall, root screens, existing screenshots/listings, and brand rules. If given an App Store URL, run `scripts/scrape.mjs` and save JSON under `.appstore-screenshots/scraped/`. Ask only for missing facts that change direction: app name, devices, locales, panel count.
2. Initialize:

   ```bash
   node <skill-dir>/scripts/scaffold.mjs --output-dir .appstore-screenshots
   ```

   Work from `.appstore-screenshots/config.json`. Keep composites in `.appstore-screenshots/composites/` and final panels in a fresh directory under `.appstore-screenshots/panels/`. The crop helper replaces matching filenames.

3. Plan 3-5 install-focused benefits. Put the clearest value in panel 1. Keep captions readable in search results, concrete, truthful, localizable, and useful as standalone panels.
4. Generate or assemble visuals. Use real app screenshots when accuracy matters; use image generation only for marketing composites. Keep important text/device edges crop-safe. Do not fake store badges, download buttons, nonexistent features, or misleading UI.
5. Crop:

   ```bash
   node <skill-dir>/scripts/crop.mjs \
     --input .appstore-screenshots/composites/iphone-en.png \
     --device iphone \
     --output-dir .appstore-screenshots/panels/iphone/en
   ```

6. Validate dimensions, file count and small thumbnails. Record reviewed outputs from crop JSON in `manifest.json` yourself. For an authorized upload, use `appstore-screenshot-validator`.

## Workspace

- `.appstore-screenshots/config.json`: app, App Store URL, devices, locales, panel count, colors, benefits.
- `.appstore-screenshots/manifest.json`: generated/cropped inventory.
- `.appstore-screenshots/scraped/`: optional public App Store metadata.
- `.appstore-screenshots/composites/`: source composites.
- `.appstore-screenshots/panels/`: upload-ready panels.

## Presets

| Device | Composite | Panel | Key |
| --- | --- | --- | --- |
| iPhone large display | `3870x2796` | `1290x2796` | `iphone` |
| iPad | `6144x2732` | `2048x2732` | `ipad` |

These are sample canvases. They may not cover all required sizes. The helper divides a composite into three horizontal panels with center cropping. For other sizes or layouts use the app asset pipeline. Inspect edge clipping and alpha before delivery.

## Quality Bar

Use real product language, high-contrast short headlines, truthful UI, meaning-based localization, and repeated crop/size validation. Do not upload until the user approves final panels or explicitly asks for automated upload.
