# App Store Metadata Sync Command Reference

## Canonical Workflow

The pull examples assume an empty destination. With existing edits, pull elsewhere and compare. Validate the requested version only. The write examples below require authorization.

```bash
asc metadata pull --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata"
```

If multiple app-info records exist:

```bash
asc apps info list --app "APP_ID" --output table
asc metadata pull --app "APP_ID" --app-info "APP_INFO_ID" --version "1.2.3" --platform IOS --dir "./metadata"
```

Edit:

- `metadata/app-info/<locale>.json`: `name`, `subtitle`, `privacyPolicyUrl`, `privacyChoicesUrl`, `privacyPolicyText`
- `metadata/version/<version>/<locale>.json`: `description`, `keywords`, `marketingUrl`, `promotionalText`, `supportUrl`, `whatsNew`

Copyright is not localized:

```bash
asc versions update --version-id "VERSION_ID" --copyright "2026 Your Legal Entity"
```

Validate and apply:

```bash
asc metadata validate --dir "./metadata" --version "1.2.3" --output table
asc metadata validate --dir "./metadata" --version "1.2.3" --subscription-app --output table
asc metadata push --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata" --dry-run --output table
asc metadata push --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata"
```

Inspect the installed [metadata behavior](https://github.com/rorkai/App-Store-Connect-CLI/blob/main/website/src/content/docs/commands/metadata.mdx)
before a write. In particular, omitted fields preserve remote values, while
supported fields set to JSON `null` can clear them. Inspect `default.json`
fallbacks for unexpected locale changes. With `--allow-deletes`, a missing
localization in a managed directory can mean deletion, even when that
directory is empty. Do not enable deletes or confirm clears without exact
scope and an approved dry-run diff.

## Keywords

Use `diff` to compare existing files. For a CSV preview include `--dry-run`.
Both import and sync can write local files without `--confirm`. Only apply
the reviewed changes for the intended version and locales.

```bash
asc metadata keywords diff --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata"
asc metadata keywords apply --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata" --confirm
asc metadata keywords import --dir "./metadata" --version "1.2.3" --locale "en-US" --input "./keywords.csv" --dry-run
asc metadata keywords sync --app "APP_ID" --version "1.2.3" --platform IOS --dir "./metadata" --input "./keywords.csv" --dry-run
```

## Quick Edits

Always pass `--version-id` or `--version` plus `--platform` for version fields:

```bash
asc apps info edit --app "APP_ID" --version-id "VERSION_ID" --locale "en-US" --whats-new "Bug fixes"
asc apps info edit --app "APP_ID" --version "1.2.3" --platform IOS --locale "en-US" --description "..."
asc apps info edit --app "APP_ID" --version "1.2.3" --platform IOS --locale "en-US" --keywords "keyword1,keyword2"
```

For app-info setup:

```bash
asc app-setup info set --app "APP_ID" --primary-locale "en-US" --privacy-policy-url "https://example.com/privacy"
asc app-setup info set --app "APP_ID" --locale "en-US" --name "Your App" --subtitle "Your subtitle"
```

## Alternate Formats

`.strings`:

```bash
asc localizations download --version "VERSION_ID" --path "./localizations"
asc localizations upload --version "VERSION_ID" --path "./localizations" --dry-run
asc localizations upload --app "APP_ID" --type app-info --app-info "APP_INFO_ID" --path "./app-info-localizations" --dry-run
```

Fastlane legacy:

```bash
asc migrate export --app "APP_ID" --version-id "VERSION_ID" --output-dir "./fastlane"
asc migrate validate --fastlane-dir "./fastlane"
asc migrate import --app "APP_ID" --version-id "VERSION_ID" --fastlane-dir "./fastlane" --dry-run
```

Limits: name/subtitle 30, keywords 100 UTF-8 bytes, description/What's New 4000,
promotional text 170. Use table output for human verification and JSON for
automation.
