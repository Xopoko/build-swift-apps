# App Store listing checks

Use Apple's [platform version fields](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)
and [app information](https://developer.apple.com/help/app-store-connect/reference/app-information/app-information/)
for current requirements.

| Field | Budget per locale |
| --- | --- |
| App name | 2 to 30 characters |
| Subtitle | Up to 30 characters |
| Keywords | 100 UTF-8 bytes, including separators |
| Description | 4,000 characters |
| What's New | 4,000 characters for updates, absent on first release |
| Promotional text | 170 characters |

Check `len(value.encode("utf-8"))` in Python on the decoded keyword string.
A field of 51 two-byte letters exceeds the limit even when CLI validation
passes. Keep whole graphemes. Check each comma-separated term against
Apple's greater-than-two-character rule and exclude names of other apps
and companies.

## Editorial signals

- Flag redundant terms, spaces after commas, invalid separators and repeated
  terms already in the app or company name.
  Show what would be lost and how much space a revision saves.
- Check whether a shorter subtitle is already clear. Filling every byte is
  optional. Use accurate local terms and assess description coverage as
  a readability issue.
- Preserve meaningful phrases. For writing systems without spaces, inspect
  natural boundaries with a native-language reader. Treat diacritic,
  inflection or transliteration variants as candidates for review.
- Use storefront-specific evidence to rank suggestions. Distinguish measured
  demand from hypotheses. Screen text recognition, keyword combinations and
  changes to ranking require evidence beyond a metadata diff.
