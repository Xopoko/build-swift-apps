---
name: appstore-metadata-sync
description: "Edit, validate or sync App Store metadata JSON and migrate legacy fastlane listings."
---

# App Store Metadata Sync

Prefer canonical `asc metadata` JSON for app-info and version fields. Use `.strings` or fastlane flows only when specifically needed.

Use `appstore-metadata-localizer` when the main work is translation/adaptation across locales. Use `appstore-release-notes-writer` for What's New copy. Use `appstore-subscription-localizer` for subscription, group, or IAP display-name localizations.

## Workflow

1. Inspect the requested version and existing edits first. For a live comparison pull into a separate empty directory. Preserve uncommitted local metadata.
2. Resolve `APP_INFO_ID` when multiple app-info records exist.
3. Edit the owning JSON fields: app-info fields for name/subtitle/privacy text and version fields for description, keywords, marketing URL, promotional text, support URL, and What's New.
4. Validate locally and run `push --dry-run`. Inspect all fields and locale changes, including fallback or deletion. Apply only authorized differences and read back the targeted records. Follow [ASC operations](../../shared/asc/operations.md).
5. Use alternate `.strings` or fastlane migration flows only for legacy repos or explicit user requests.

## References

- `references/appstore-metadata-sync.md` for detailed canonical JSON, keyword, quick-edit, `.strings`, and fastlane commands.
