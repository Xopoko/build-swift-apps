# App Store Subscription Localizer Command Reference

## Supported Locales

Apple's current App Store localization reference is authoritative. When an App
Store version ID is available, also check the live CLI catalog with
`asc localizations supported-locales --version "VERSION_ID" --output table`.

## Resolve IDs

```bash
asc subscriptions groups list --app "APP_ID" --output table
asc subscriptions list --group-id "GROUP_ID" --output table
asc iap list --app "APP_ID" --output table
```

## Select the intended editable version

```bash
asc subscriptions versions list --subscription-id "SUB_ID" --paginate
asc subscriptions groups versions list --group-id "GROUP_ID" --paginate
asc iap versions list --iap-id "IAP_ID" --paginate
```

Match the target product, draft and state. A read by product ID can select
the live version if no draft exists. Use the resource's explicit version ID
for a consistent comparison. Check installed help for older CLI versions.

## List Existing Localizations

```bash
asc subscriptions versions localizations list --version-id "SUB_VERSION_ID" --paginate --output table
asc subscriptions groups versions localizations list --version-id "GROUP_VERSION_ID" --paginate --output table
asc iap versions localizations list --version-id "IAP_VERSION_ID" --paginate --output table
```

## Create Missing Locales

Choose just the authorized change for the selected version.

```bash
asc subscriptions versions localizations create --version-id "SUB_VERSION_ID" --locale "LOCALE" --name "Display Name"
asc subscriptions groups versions localizations create --version-id "GROUP_VERSION_ID" --locale "LOCALE" --name "Group Display Name"
asc iap versions localizations create --version-id "IAP_VERSION_ID" --locale "LOCALE" --name "Display Name"
```

For a subscription group, add `--custom-app-name` if supplied. For an IAP
or subscription, use `--description` when requested.

## Update Existing Locales

```bash
asc subscriptions versions localizations update --id "LOC_ID" --name "New Name"
asc subscriptions groups versions localizations update --id "LOC_ID" --name "New Group Name"
asc iap versions localizations update --localization-id "LOC_ID" --name "New Name"
```

For full-app coverage: list groups, localize each group, list each group's
subscriptions, localize each subscription, then localize IAPs.

## Rules

- Never create before listing; duplicate locale creates fail.
- Skip locales that already exist unless the user asked to update.
- Reuse a single name across locales only if it is intended to stay invariant.
- Pass `--description` only when supplied.
- Use table output for verification, JSON for automation.
- Process many products sequentially by group for readable output.
- On per-locale failure, record the locale/error, continue, and report all failures together.
- Verify with the matching list command after the batch.
