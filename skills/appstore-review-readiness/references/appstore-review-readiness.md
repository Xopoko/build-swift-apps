# App Review commands

Check the installed command's help and the
[ASC review guide](https://github.com/rorkai/App-Store-Connect-CLI/blob/main/website/src/content/docs/commands/review.mdx).
Examples use iOS. Use the actual target platform and IDs. Execute only
requested operations under [ASC operations](../../../shared/asc/operations.md).

## Readiness checks

```bash
asc builds info --build-id "BUILD_ID"
asc review status --app "APP_ID" --version-id "VERSION_ID"
asc review doctor --app "APP_ID" --version-id "VERSION_ID"
asc validate --app "APP_ID" --version-id "VERSION_ID" --platform IOS --strict --output json
```

If using a version string pass `--version "1.2.3"` instead of `--version-id`.
Verify the intended build is processed, valid and attached. Inspect individual
findings and coverage warnings. Strict validation can fail on warnings.
If supported and an authorized web session is already available, `--deep`
can check additional web-only state. Treat missing evidence as unverified.

## Diagnose the reported issue

Choose only the relevant reads.

```bash
asc encryption declarations list --app "APP_ID"
asc apps content-rights view --app "APP_ID"
asc metadata validate --dir "./metadata" --output table
asc screenshots list --version-localization "LOC_ID" --output table
asc validate iap --app "APP_ID" --output table
asc validate subscriptions --app "APP_ID" --output table
```

Use the owning metadata, screenshot or product skill for scoped repairs.
Check existing encryption declarations against the binary and the owner's
answers. Verify App Privacy, agreements, regulatory declarations and first
submission attachments in App Store Connect where needed. Never fill these
from a template. Experimental `asc web` commands can require a signed-in
session. Keep web authentication separate from API credentials.

## Stage a processed build

Preview the exact metadata and build changes. If no metadata changes are
intended, check the installed help before including a metadata directory.

```bash
asc release stage --app "APP_ID" --version "1.2.3" --build-id "BUILD_ID" \
  --metadata-dir "./metadata" --dry-run --output json
```

For authorized staging only, replace `--dry-run` with `--confirm`. Verify
the resulting version, metadata and build relationship. Rerun validation.

## Review items and submission

Inspect existing submissions first.

```bash
asc review submissions-list --app "APP_ID" --paginate
asc review items-list --submission "SUBMISSION_ID"
```

For an approved submission with an existing build, create a draft only if
needed, then add only missing review items. Resolve IDs from each response.

```bash
asc review submissions-create --app "APP_ID" --platform IOS
asc review items-add --submission "SUBMISSION_ID" --item-type appStoreVersions --item-id "VERSION_ID"
```

Verify all included items, including digital goods and Game Center if
applicable. If the public API lacks a required attachment, use the authorized
App Store Connect UI. With explicit authorization to submit the verified draft,
use `asc review submissions-submit --id "SUBMISSION_ID" --confirm`.

For a new IPA, preview the combined upload, version creation or selection,
build attachment and review submission when supported.

```bash
asc publish appstore --app "APP_ID" --ipa "./App.ipa" --version "1.2.3" --submit --dry-run
```

Inspect the existing draft. Submitting can include subscription items that
are already in it. Only replace `--dry-run` with `--confirm` if the complete
set of changes and items is authorized. Check the receipt and live state
after an interruption. Avoid re-uploading a processed binary.

## Monitor and recover

```bash
asc submit status --id "SUBMISSION_ID"
asc submit status --version-id "VERSION_ID"
```

Inspect rejection messages and [resolve outstanding items](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/manage-a-submission-with-unresolved-issues/)
before resubmitting. Cancellation removes items from the review queue. Only
for a specific authorized cancellation, use
`asc submit cancel --id "SUBMISSION_ID" --confirm` and verify the outcome.
