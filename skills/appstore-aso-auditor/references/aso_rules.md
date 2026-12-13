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

Use `len(value.encode("utf-8"))` in Python to check keyword bytes. The word
`cafe` is four bytes. A word with four two-byte letters takes eight bytes.
Do not truncate by bytes or split a grapheme. Verify the proposed value in
the target locale.

## Editorial signals

- Flag redundant terms, spaces after commas, invalid separators, irrelevant
  company or competitor names and repeated terms already in the app name.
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
