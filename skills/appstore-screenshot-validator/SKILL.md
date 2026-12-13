---
name: appstore-screenshot-validator
description: "Check and repair App Store screenshot dimensions, color and alpha on copies before upload."
---

# App Store Screenshot Validator

Use `asc` where available. On a Mac, `sips` can inspect local files offline if the CLI is unavailable. Separate measured file properties from current store requirements.

## Workflow

1. Query the installed size catalog with `asc screenshots sizes --all`. Cross-check the selected family with [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) if in doubt.
2. Check `asc screenshots validate --help` and use the selected device type when supported. Inspect dimensions, format, color and alpha on each PNG or JPEG.
3. For validation only, return per-file results and stop before making any changes. Local file checks do not require ASC credentials.
4. For requested repairs, preserve originals and aspect ratio. Write converted copies to a new directory, then validate each copy and report remaining failures.
5. For upload requests, follow [ASC operations](../../shared/asc/operations.md). Preview with `asc screenshots upload --dry-run` for the exact localization and device. Confirm replacement or deletion separately. Verify order and processing state after upload.

## References

- `references/appstore-screenshot-validator.md` for detailed `asc`, `sips`, filename cleanup, validate, and upload commands.
