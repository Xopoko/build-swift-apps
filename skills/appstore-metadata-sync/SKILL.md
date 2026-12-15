---
name: appstore-metadata-sync
description: "Edit, validate or sync App Store metadata JSON and migrate legacy fastlane listings."
---

# App Store Metadata Sync

Keep the project's existing source format. Use canonical `asc metadata`
JSON for new listings or a requested migration.

Use `appstore-metadata-localizer` when the main work is translation/adaptation across locales. Use `appstore-release-notes-writer` for What's New copy. Use `appstore-subscription-localizer` for subscription, group, or IAP display-name localizations.

## Workflow

1. Inspect the requested version and existing edits first. For a live comparison pull into a separate empty directory. Preserve uncommitted local metadata.
2. Edit only the requested fields. App-info owns name, subtitle and privacy
   text. Version metadata owns description, keywords, marketing URL,
   promotional text, support URL and What's New.
3. Validate JSON offline with `asc metadata validate --dir "./metadata" --version "1.2.3"`
   for the actual version. Check [keyword bytes](../appstore-aso-auditor/references/aso_rules.md)
   independently. Stop here for a local edit or check.
4. For a live sync follow [ASC operations](../../shared/asc/operations.md).
   Resolve `APP_INFO_ID` when multiple records exist. Use the same selection
   for pull, `push --dry-run` and apply. Inspect fallback and deletion effects.
   Apply only authorized differences and read back the targeted records.

## References

- `references/appstore-metadata-sync.md` for detailed canonical JSON, keyword, quick-edit, `.strings`, and fastlane commands.
