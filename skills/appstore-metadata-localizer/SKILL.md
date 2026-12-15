---
name: appstore-metadata-localizer
description: "Translate and adapt App Store listing names, subtitles, descriptions and keywords for target locales."
---

# App Store Metadata Localizer

Keep storefront copy in listing metadata. For an in-app `.xcstrings`
request use the [catalog workflow](../../shared/xcode-mcp.md#documentation-and-app-localization).

Use supplied source files for offline translation. Download to a separate directory if live data is needed. Upload only when authorized for the exact target and reviewed diff.

Use `appstore-metadata-sync` for canonical JSON field edits that are not translation-first. Use `appstore-release-notes-writer` when the requested artifact is only What's New or promotional text. Use `appstore-subscription-localizer` for subscription, group, or IAP display names.

## Workflow

1. Identify the source locale, target locales and existing translations.
   For a requested live comparison [resolve the IDs](../appstore-connect-cli/references/resolve-ids.md)
   and download the selected records or inspect `asc localizations list`.
2. Translate from the actual source. Preserve formatting and adapt search
   terms to each locale. Check [field limits](../appstore-aso-auditor/references/aso_rules.md)
   independently, especially the UTF-8 keyword budget.
3. Return the drafts or local diff and any coverage gaps. For canonical
   JSON follow [metadata validation](../appstore-metadata-sync/SKILL.md).
4. For a requested `.strings` upload, use `asc localizations upload --dry-run`
   for the matching version or app-info record. Compare with the live values,
   apply only the authorized diff and verify with `asc localizations list`.

## Translation Rules

Match existing localized voice and preserve brand names, URLs and product claims. Omit What's New on a first release.

## References

- `references/appstore-metadata-localizer.md` for supported locales, detailed ASC commands, field scope, `.strings` format, and translation rules.
