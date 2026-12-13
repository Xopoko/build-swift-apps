---
name: appstore-id-resolver
description: "Map names and bundle IDs to App Store Connect app, version, build, TestFlight or review IDs."
---

# App Store ID Resolver

Use this skill to map names to IDs needed by other commands.

## App ID
- By bundle ID or name:
  - `asc apps list --bundle-id "com.example.app"`
  - `asc apps list --name "My App"`
- If necessary use `asc apps list --paginate`. Prefer explicit IDs in follow-up commands.

## Build ID
- Latest build:
  - `asc builds info --app "APP_ID" --latest --version "1.2.3" --platform IOS`
- Recent builds:
  - `asc builds list --app "APP_ID" --sort -uploadedDate --limit 5`

## Version ID
- `asc versions list --app "APP_ID" --paginate`

## TestFlight IDs
- Groups:
  - `asc testflight groups list --app "APP_ID" --paginate`
- Testers:
  - `asc testflight testers list --app "APP_ID" --paginate`

## Pre-release version IDs
- `asc testflight pre-release list --app "APP_ID" --platform IOS --paginate`

## Review submission IDs
- `asc review submissions-list --app "APP_ID" --paginate`

## Output tips
- Output defaults are TTY-aware: interactive terminals use tables, while pipes,
  files, and CI use JSON.
- For automation, always pass `--output json`; use `--pretty` only when a human
  needs formatted JSON. For human viewing, use `--output table` or
  `--output markdown`.

## Guardrails
- Prefer `--paginate` on list commands to avoid missing IDs.
- Match team, bundle ID, platform, version and build as applicable. Never pick the first fuzzy match. Return the mapping, query and unresolved candidates without disclosing tester data.
