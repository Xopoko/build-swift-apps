---
name: appstore-ads-operator
description: "Manage Apple Ads campaigns, targeting, keywords, creatives and performance reports with asc ads."
---

# App Store Ads Operator

Use supplied reports offline. For live work Apple Ads uses separate
credentials. Start with `asc ads auth status` and verify the organization
and ad account. For reports check date range, time zone, currency and
pagination. Report incomplete data.

## Account and access

Check the installed `asc ads --help`. These examples use the Apple Ads Platform
API v1 surface. Check subcommand help for each payload and supported filters.
Use an ad account ID for account operations. An organization can contain
several accounts.

```bash
asc ads auth status --output json
asc ads auth discover --output json
asc ads me view --output json
asc ads acls list --output json
```

Only for explicit credential setup, supply a protected Apple Ads key path
and the matching organization and ad account. Avoid printing secrets.

```bash
asc ads auth login --name "Marketing" --client-id "$ASC_ADS_CLIENT_ID" \
  --team-id "$ASC_ADS_TEAM_ID" --key-id "$ASC_ADS_KEY_ID" \
  --private-key "$ASC_ADS_PRIVATE_KEY_PATH" --org "$ASC_ADS_ORG_ID" \
  --ad-account "$ASC_ADS_AD_ACCOUNT_ID" --network
```

## Reads

Inspect each query or report payload, including pagination and campaign
filters. Check that results match the requested account and reporting period.

```bash
asc ads campaigns find --ad-account "ACCOUNT_ID" --file selector.json
asc ads campaigns view --ad-account "ACCOUNT_ID" --campaign "CAMPAIGN_ID"
asc ads ad-groups find --ad-account "ACCOUNT_ID" --file groups.json
asc ads apps search --ad-account "ACCOUNT_ID" --query "My App" --limit 10
asc ads product-pages find --ad-account "ACCOUNT_ID" --file pages.json
asc ads creatives find --ad-account "ACCOUNT_ID" --file creatives.json
asc ads geo search --ad-account "ACCOUNT_ID" --supply-source APPSTORE --query "San Francisco" --country-code US --page-size 10
asc ads reports apps campaigns --ad-account "ACCOUNT_ID" --file reporting-request.json
asc ads reports apps keywords --ad-account "ACCOUNT_ID" --file reporting-request.json
```

For raw API gaps inspect `asc ads api request --help`. Use the version and
endpoint supported by the installed command, for example
`asc ads api request --method GET --path v1/me`.

## Live changes

Require authorization for the exact ad account, resource IDs, changes,
status, dates and spending limits. Even a paused campaign is a live write.
Confirm the account in the payload matches the flag. Avoid creating test
campaigns just to verify credentials.

- For a paused campaign, set top-level `status` to `PAUSED` and inspect
  `asc ads campaigns create --ad-account "ACCOUNT_ID" --file campaign.json`.
- For changes to budget or targeting inspect `asc ads campaigns update --help`.
- For ad groups and keyword batches inspect `asc ads ad-groups create --help`
  or `asc ads targeting-keywords create-bulk --help`. Bind parent IDs in
  the reviewed payload.
- For deletion, check the exact ID with `asc ads targeting-keywords delete --help`
  or `asc ads campaigns delete --help`. Verify affected children first.

Use `--confirm` only for an authorized effect. Verify each result by ID.
After an uncertain response, reconcile IDs and remote state before retrying.
