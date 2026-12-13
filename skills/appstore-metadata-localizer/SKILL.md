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

1. Confirm current `asc localizations` flags, then resolve app, version, and app-info IDs deterministically.
2. Download source and existing localizations; if download is unavailable, inspect with `asc localizations list`.
3. Translate one target locale at a time from the source locale. Preserve formatting and meaning; do not translate from memory.
4. Adapt keywords for native App Store search behavior instead of literal translation.
5. For `.strings`, use `asc localizations upload --dry-run` for the matching version or app-info record. It checks the file syntax, supported fields, and field limits. For canonical JSON, use `asc metadata validate` and follow `appstore-metadata-sync` for push.
6. If the CLI or required authentication is unavailable, translate from supplied source files and report which locales could be translated and what still needs validation or upload.
7. Review the diff before applying approved changes, then verify with the matching `asc localizations list` command.

## Translation Rules

Match existing localized voice and preserve brand names, URLs and product claims. Check UTF-8 byte length for keywords. Omit What's New on a first release.

## References

- `references/appstore-metadata-localizer.md` for supported locales, detailed ASC commands, field scope, `.strings` format, and translation rules.
