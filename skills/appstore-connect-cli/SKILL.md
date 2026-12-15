---
name: appstore-connect-cli
description: "Use asc to resolve App Store Connect IDs, check authentication, discover commands and inspect API schemas."
---

# App Store Connect CLI

Check `asc version` and `asc auth status` when needed. Use
[ASC operations](../../shared/asc/operations.md) for writes. Route Apple Ads
credentials and campaigns to `appstore-ads-operator`.

For names, bundle IDs, versions, builds, TestFlight or review IDs use
[resource lookup](references/resolve-ids.md). Report ambiguous matches.
A lookup ends with IDs and their evidence.

## Discovery

- Start with `--help`: `asc --help`, `asc builds --help`, `asc builds list --help`.
- Use deterministic command search:
  - `asc search "submit app for review"`
  - `asc search --output table "upload build"`
- Inspect bundled ASC schemas before API-facing commands:
  - `asc schema --pretty "GET /v1/apps"`
  - `asc schema --method POST appStoreVersions`
- Explain workflow coverage:
  - `asc capabilities --area release --output table`
  - `asc capabilities --status not-public-api --output markdown`

## Command Rules

- Prefer current verbs shown by help: `view` for reads, `edit` for update-only availability, and `set` only where the CLI models replacement/configuration.
- Use explicit long flags in automation.
- For read-only ASC queries, check `asc --help` for `--read-only`. When
  supported, use `ASC_READ_ONLY=1` on those commands to refuse mutating HTTP
  requests. This does not sandbox local scripts or authorize data access.
- Separate read examples from live writes. Check the installed help for confirmation flags.
- Use `--paginate` only when all pages are needed.
- For list and view commands request `--output json` when available.
  For downloads and exports check the flag type. `--output` can be a file
  path, with `--output-format` controlling the receipt.

Examples:

```bash
asc apps view --id "APP_ID"
asc versions view --version-id "VERSION_ID"
```

## Auth

Check the active credential source. A bearer token or token command can
override a named profile. `asc auth status --validate` can check every
stored credential over the network. Use a narrow authorized read for a
single target. Only run `asc auth login` for requested
setup. Use a protected private key file and check `--key-type` for team,
individual or enterprise keys. For CI, use secret injection and check
`ASC_KEY_ID`, `ASC_ISSUER_ID` where applicable and `ASC_PRIVATE_KEY_PATH`
without printing their values. Verify any `ASC_APP_ID` default. Web
capability checks require a separate authorized web session.

## Timeouts

`ASC_TIMEOUT` / `ASC_TIMEOUT_SECONDS` control request timeouts. `ASC_UPLOAD_TIMEOUT` / `ASC_UPLOAD_TIMEOUT_SECONDS` control uploads.
