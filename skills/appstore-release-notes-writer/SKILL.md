---
name: appstore-release-notes-writer
description: "Draft or translate App Store What's New notes and promotional text from changes, git history or a brief."
---

# App Store Release Notes Writer

Draft from the actual changes in the requested release. Use
[Apple's field definitions](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)
and the [writing examples](references/release_notes_guidelines.md) when needed.

1. Resolve the version, primary locale and requested locales from the brief
   and project. For a first version, What's New is unavailable. Use the
   requested listing or promotional fields instead.
2. Prefer user-provided release facts or compare the previous shipped tag
   with the target revision (`git log --oneline --no-merges <previous>..<target>`).
   Check user-visible effects against the diff. Exclude unreleased work,
   internal changes and unsupported performance claims.
3. Lead with the most useful change. Keep What's New within 4,000 characters
   and optional promotional text within 170. Match the product voice and
   localize on request. Return exact drafts and counts per locale.
4. For requested file edits, update just `whatsNew` and/or `promotionalText`
   in `metadata/version/<version>/<locale>.json`. A copywriting request ends
   with drafts or local edits. No App Store credentials are needed.
5. For an authorized publication, follow `appstore-metadata-sync`. Check the
   dry-run diff for unrelated changes, verify each uploaded field and
   reconcile partial failures before retrying.

Use `appstore-metadata-localizer` for full listings or
`appstore-subscription-localizer` for product names.
