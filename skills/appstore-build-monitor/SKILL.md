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
asc builds wait --build-id "BUILD_ID" --timeout 5m
```

Check `asc builds wait --help` first. If unavailable, poll `info` at a bounded
interval until the agreed deadline. Report processing state, build number,
build ID and errors. A timeout is pending unless the response proves failure.
A processed build still needs separate distribution or review checks.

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
