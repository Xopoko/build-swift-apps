---
name: appstore-screenshot-validator
description: "Check and repair App Store screenshot dimensions, color and alpha on copies before upload."
---

# App Store Screenshot Validator

Inspect local files with macOS `sips`. Separate measured file properties from
current store requirements. Offline, report any unverified requirements.

## Workflow

1. Match the app's supported families and orientations to [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/).
   Check the submission date and build SDK separately from the deployment
   target. Apple lists an April 2027 requirement for iPhone Duo screenshots
   with the iOS 27.1 SDK or later. Recheck the effective date before
   treating missing Duo assets as a blocker.
2. Run `sips -g format -g pixelWidth -g pixelHeight -g hasAlpha -g space "$FILE"`
   on each file. Compare the dimensions, format, color space and alpha with the
   intended slot. For an existing `asc` pipeline also check the device type
   with `asc screenshots sizes --all` and `asc screenshots validate --help`.
   For ASC coverage on a matching iOS export use
   [validation with the IPA](../appstore-review-readiness/references/appstore-review-readiness.md#readiness-checks).
   Compare UIDeviceFamily, primary locale and actual delivered sets. A missing
   export leaves iPad support uncertain. Check other locales independently.
   For event placements use [In-App Events](../appstore-in-app-events/SKILL.md).
3. For validation only, return per-file results and stop before making any changes. Local file checks do not require ASC credentials.
4. For requested repairs, preserve originals and aspect ratio. Write converted copies to a new directory, then validate each copy and report remaining failures.
5. For upload requests, follow [ASC operations](../../shared/asc/operations.md). Preview with `asc screenshots upload --dry-run` for the exact localization and device. Confirm replacement or deletion separately. Verify order and processing state after upload.

## References

- `references/appstore-screenshot-validator.md` for detailed `asc`, `sips`, filename cleanup, validate, and upload commands.
