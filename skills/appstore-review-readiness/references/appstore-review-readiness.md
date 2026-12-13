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
Check `asc validate --help` and add only relevant options to the exact version.

- `--ipa "$IPA"` reads the iOS device families for iPad screenshot checks.
  Match identity and build before using the export.
- `--check-urls` requests public listing URLs. Skip for offline work and
  private links. Review redirects, language and actual destination content.
- `--deep` adds supported public API attachment checks and may use an
  existing authorized Apple web session for privacy, subscriptions and
  agreements. Treat missing evidence as unverified. Inspect the ordered
  remedies without executing generated commands automatically.

## Diagnose the reported issue

Choose only the relevant reads.

```bash
asc encryption declarations list --app "APP_ID"
asc apps content-rights view --app "APP_ID"
asc metadata validate --dir "./metadata" --version "1.2.3" --output table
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

For a build attachment alone, inspect the existing relationship first.
If a change is authorized, use `asc versions attach-build --version-id "VERSION_ID" --build-id "BUILD_ID"`
and verify it. Use `release stage` only for a broader request. It can create
a version and requires a metadata source. Preview the changes first.

```bash
asc release stage --app "APP_ID" --version "1.2.3" --build-id "BUILD_ID" \
  --metadata-dir "./metadata" --dry-run --output json
```

For authorized staging only, replace `--dry-run` with `--confirm`. Verify
the resulting version, metadata and build relationship even on failure.
A final validation error can leave earlier stages applied. Compare the
checkpoint with remote state before resuming.

## Review items and submission

Inspect existing submissions first.

```bash
asc review submissions-list --app "APP_ID" --paginate
asc review items-list --submission "SUBMISSION_ID" --paginate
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

## Digital goods

Check [Apple's submission rules](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-purchase/)
for each type separately. For consumables, non-consumables, auto-renewable
subscriptions and non-renewing subscriptions, include a new app version
in the same draft as the first item of each type. Subsequent standalone
items require an approved item of that type and an approved app version. Include a new subscription group with at least one
of its subscriptions. Check group approval for each new subscription.

Inspect `asc review items-add --help` for `inAppPurchaseVersions`,
`subscriptionVersions` and `subscriptionGroupVersions`. Use the editable
**version** ID for each item. Check draft membership using `items-list`
with the matching singular relationships in `--include` and all pages.
Resolve omissions before submitting. Adding items and submitting the whole
draft are separate operations.

## Investigate a rejection

Use `asc review history --app "$APP_ID" --platform "$PLATFORM" --version "$VERSION" --paginate`
to identify the attempt. Read the actual message, attachments and item
status separately. A historical outcome cannot explain the rejection.
Map each reviewer step to a device, locale, account state and build.
Reproduce on the same release where possible, then check the
[applicable guideline and product evidence](../../appstore-compliance-auditor/SKILL.md).
Distinguish a metadata fix, a binary change and a missing explanation.

Draft a concise reply addressing each point with the change, tested
version, exact navigation and remaining limitations. Supply demo access
only through the approved private channel. If disputing an observation,
give reproducible counterevidence and the relevant rule. Sending a reply,
appealing and resubmitting each need their own scope.

## Monitor and recover

For a requested watch, `asc status --app "$APP_ID" --until review-done --timeout 2h`
tracks the latest version. Use it only when that resolves to the requested
target and adjust the timeout to the agreed window. Otherwise poll the
exact submission with bounded backoff. On completion, rejection, timeout
or target drift re-read the intended submission and its items. A timeout
leaves the outcome pending. Never trigger a retry of the submission itself.

```bash
asc submit status --id "SUBMISSION_ID"
asc submit status --version-id "VERSION_ID"
```

Inspect rejection messages and [resolve outstanding items](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/manage-a-submission-with-unresolved-issues/)
before resubmitting. Cancellation removes items from the review queue. Only
for a specific authorized cancellation, use
`asc submit cancel --id "SUBMISSION_ID" --confirm` and verify the outcome.
