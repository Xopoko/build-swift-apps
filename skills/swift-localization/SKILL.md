---
name: swift-localization
description: Localize Swift apps with string catalogs, .strings and .stringsdict. Use to add languages, change the source or fallback language, fix placeholders, plurals, InfoPlist text, package bundles or RTL layout and audit built localized resources.
---

# Swift localization

For a single string, edit the existing resource, check its placeholders
and build. Use this workflow for a new language, a bulk pass, a change of
default or a missing translation at runtime. Store listings and product
names use the [store workflows](../build-swift-apps/references/release.md).

## Map the current system

1. Find each resource and its owning target: `.xcstrings`, `.strings`,
   `.stringsdict`, InfoPlist tables, package and extension bundles, and
   custom JSON, plist or Swift tables. Keep the existing format. Migrate
   to a catalog only when asked. Edit the input of generated files.
2. Trace one string from the call site to its table and bundle. SwiftUI
   `Text` literals and `String(localized:)` use the main bundle unless
   given one. Package code needs `bundle: .module`, or `#bundle` where the
   SDK declares it. A SwiftUI `locale` environment does not redirect
   `String(localized:)` or custom lookups. Note language pickers, saved
   overrides and server copy.
3. Record the source language, locales, key counts and gaps. Run the
   [audit](#audit-resources) on the sources first. Find hardcoded user text,
   including accessibility labels, errors, notifications and permission
   prompts. Leave logs, identifiers and persisted values untranslated.

## Source and fallback language

| Request | Change |
| --- | --- |
| English when no preferred language is supported | Development region and fallback |
| English on first launch regardless of system language | The app's own language selection |
| English as the authoring language | Source language and keys in each resource |

- Align `developmentRegion`, the built `CFBundleDevelopmentRegion`, a
  package's `defaultLocalization` and any custom fallback constant. Edit
  the manifest if one generates the project.
- Before changing a catalog's `sourceLanguage`, save explicit values for
  the old language. Its text may exist only as the key. Fill the new source
  value for every key first. Changing the label translates nothing.
- Do not assume a missing key falls back to the development language.
  Preserve a saved language choice and stable keys. If keys must change,
  update every call site and locale together.

## Catalogs and extraction

Xcode extracts Swift strings into catalogs during a build when
`SWIFT_EMIT_LOC_STRINGS` is on. New keys arrive in the source language.
Keys no longer found become stale. Review stale keys before deleting them.
They can still be reached through a dynamic key or another target.
Manually added keys show the key text until given a source value. Catalog
edits in a connected Xcode workspace need the
[tool prerequisites](../../shared/xcode-mcp.md#documentation-and-app-localization).
Without them, edit the JSON directly and keep Xcode's formatting.
`xcrun xcstringstool print` lists a catalog's keys. To inspect compiler
output, run `compile` with an output directory in a temporary location.

Translate in bounded batches by file, locale and key. Freeze the key list
and a glossary first. Merge by key, never by line position or whole file.
Use one writer per file. After each batch reread the saved file and compare
expected and returned keys. A truncated response can look complete. Resume
only missing or stale keys. Preserve placeholder types and positions,
escapes, markup and links. Use positional arguments when word order
changes. Supply each language's plural categories and device variants.
Format dates, numbers and currency with the locale.

## InfoPlist and packaged resources

Localize permission prompts and display names in an `InfoPlist` table in
the target that owns the `Info.plist`. Keep the base key in `Info.plist`.
Each app, extension, framework and package bundle carries its own `.lproj`
folders. A correct source file can still be missing from the target, its
resources phase or the package's `resources` list.

## Audit resources

```bash
python3 scripts/localization_audit.py --brief --source <dir-or-catalog>
python3 scripts/localization_audit.py --source <dir-or-catalog> \
  [--source-language en] [--locale de,ar] [--built <bundle>]
```

[The audit](scripts/localization_audit.py) is read-only and prints JSON.
`--brief` prints one line: counts of checked, matched and reordered
placeholder values, built values compared and matched, error and review
counts, up to three truncated examples, unknown codes and limitation tags.
Rerun without it for every finding.
It compares keys, positional and implicit placeholders, plural categories
and device or width variants across locales. Pass `--locale` to freeze the
expected set. Otherwise it uses every locale found. With `--built`, pass one
`.app`, `.appex`, `.framework` or `.bundle` and the sources that own it. The
audit checks its `.lproj` folders, compiled `.strings` and `.stringsdict`,
raw catalogs, development region and localized usage descriptions. It lists
nested bundles for separate runs. Exit 0 means `pass`. `fail` lists errors.
`incomplete` lists unknowns such as an empty table, an unlisted plural
language or an unknown source language. A catalog key without a source
value counts as implicit source text. A missing value is an error only
when the key was extracted with a value. Plural checks use a CLDR subset
for integer counts. Review findings need judgment, for example text
identical to the source. Read `limitations` before reporting coverage. Keep reports out
of Git.

## Verify the installed app

Follow [runtime checks](references/runtime.md) for language selection,
layout, RTL and accessibility. Report the locales and screens exercised,
audit results, remaining gaps and translations needing a fluent reviewer.
