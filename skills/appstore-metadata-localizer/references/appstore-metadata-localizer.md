# App Store Metadata Localizer Reference

## ASC Rules

- Confirm flags first: `asc localizations --help`, `download --help`, `upload --help`, `asc apps info edit --help`.
- Use explicit long flags and JSON for automation; table output is for human selection.
- Use [resource lookup](../../appstore-connect-cli/references/resolve-ids.md) when multiple records match.
- Do not upload translations without user approval.

## Scope

- Version fields: `description`, `keywords`, `whatsNew`, `supportUrl`, `marketingUrl`, `promotionalText`.
- App-info fields: `name`, `subtitle`, `privacyPolicyUrl`, `privacyChoicesUrl`, `privacyPolicyText`.
- Compare the CLI catalog with configured locales using
  `asc localizations supported-locales --version "VERSION_ID" --output table`.
  Check [Apple's supported locales](https://developer.apple.com/help/app-store-connect/reference/app-information/app-store-localizations/)
  when coverage is uncertain. An older CLI can have a stale catalog.

## Resolve IDs

```bash
asc apps list --output table
asc versions list --app "APP_ID" --state PREPARE_FOR_SUBMISSION --output table
asc apps info list --app "APP_ID" --output table
```

## Download

Download source and existing localizations:

```bash
asc localizations download --version "VERSION_ID" --path "./localizations"
asc localizations download --app "APP_ID" --type app-info --app-info "APP_INFO_ID" --path "./app-info-localizations"
```

If download is unavailable, inspect with `asc localizations list ...`.

## Strings Format

Keep the two record types in separate directories. A version file can contain

```text
"description" = "...";
"keywords" = "native,search,terms";
"whatsNew" = "...";
"promotionalText" = "...";
```

An app-info file for the same locale can contain

```text
"name" = "...";
"subtitle" = "...";
```

## Upload And Verify

Validate the `.strings` files before uploading:

```bash
asc localizations upload --version "VERSION_ID" --path "./localizations" --dry-run
asc localizations upload --app "APP_ID" --type app-info --app-info "APP_INFO_ID" --path "./app-info-localizations" --dry-run
```

Upload only when validation passes and the changes are approved:

```bash
asc localizations upload --version "VERSION_ID" --path "./localizations"
asc localizations upload --app "APP_ID" --type app-info --app-info "APP_INFO_ID" --path "./app-info-localizations"
```

Verify:

```bash
asc localizations list --version "VERSION_ID" --output table
asc localizations list --app "APP_ID" --type app-info --app-info "APP_INFO_ID" --output table
```

## Translation Rules

- Follow the product voice and the conventions of each target locale.
- `description`: natural local-market copy, same formatting, <= 4000 chars.
- `keywords`: do not literally translate; choose native App Store search terms, comma-separated, no app name, <= 100 UTF-8 bytes.
- `whatsNew`: concise release-note translation.
- `promotionalText`: localized hook, <= 170 chars.
- `subtitle`: creative adaptation, <= 30 chars.
- `name`: keep original unless the user explicitly asks to translate.
