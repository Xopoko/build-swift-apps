---
name: appstore-build-monitor
description: "Track App Store build processing, find the next build number or expire old TestFlight builds."
---

# App Store Build Monitor

Match the app, platform and version. Track an upload by build ID or exact
build number. A concurrent upload can change which build is latest.

```bash
asc builds info --app "APP_ID" --version "1.2.3" --build-number "42" --platform IOS
asc builds info --build-id "BUILD_ID"
asc builds wait --build-id "BUILD_ID" --timeout 5m --fail-on-invalid
```

Inspect `asc builds wait --help`. Without `--fail-on-invalid`, an INVALID
build can exit zero. Require a matching ID and explicit VALID processing
state before continuing. INVALID and FAILED block distribution. If the
wait command is unavailable, poll `info` until the agreed deadline.
`builds info --wait` checks visibility only. Report a timeout as pending,
including the ID, build number, last observed state and any errors.
For a terminal failure inspect the build in App Store Connect and any
provided processing notice. Report the first actionable issue. Rebuilding
or uploading a replacement needs its own scope.

For discovery or numbering, choose the relevant query.

```bash
asc builds info --app "APP_ID" --latest --version "1.2.3" --platform IOS
asc builds list --app "APP_ID" --sort -uploadedDate --limit 10
asc builds next-build-number --app "APP_ID" --version "1.2.3" --platform IOS
```

## Expiration

Only for an explicit retention request, follow
[ASC operations](../../shared/asc/operations.md). Preview
`asc builds expire-all --app "APP_ID" --older-than 90d --dry-run` with the
requested filters. Check active tester groups and the exact affected IDs.
Use `asc builds expire --build-id "BUILD_ID" --confirm` for a single approved
ID or replace `--dry-run` with `--confirm` on an approved, unchanged bulk
selection. Verify expiration by ID.
