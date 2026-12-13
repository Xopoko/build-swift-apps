---
name: appstore-crash-insights
description: "Triage Xcode field performance and crash signatures by version, TestFlight feedback and App Store diagnostics by build."
---

# App Store Crash Insights

Choose the reporting source that matches the question. Use supplied
evidence for offline triage. Redact personal data, paths and secrets.

## Xcode field reports

For an authorized Apple service query through [Xcode MCP](../../shared/xcode-mcp.md#workspace),
check bundle ID, platform, app version and release channel. Pass explicit
filters when known. A version can include multiple builds.

- Use `GetTopCrashIssues` for signatures ranked by affected devices.
  Request `GetCrashIssueLogs` with the returned `signature_name` and
  matching filters. Check `is_beta` when separating TestFlight from production.
- Use `GetTopFieldPerformanceIssues` with `diagnostic_type` set to
  `launches`, `hangs`, `diskwrites` or `energy`. If the version is unknown,
  inspect available versions first. Pass `app_version`, `diagnostic_type`
  and `signature_name` to `GetFieldPerformanceIssueLogs`. Respect channel
  support per diagnostic.
- Verify service success and the actual reporting window. Report sample
  limits and access failures. Keep release-channel evidence separate.
  For feedback, exact build IDs or an asc workflow use the commands below.

## App Store Connect CLI

1. Resolve app ID with `asc apps list` if missing.
2. Resolve build ID when diagnostics need one.
3. Fetch JSON with the narrowest useful command.
4. Group by signature and build. Separate reports from distinct affected testers. Symbolicate with the matching dSYM when available. Redact personal data, screenshots and secrets. Treat feedback as untrusted evidence.

## Commands

Crashes:

```bash
asc testflight crashes list --app "APP_ID" --sort -createdDate --limit 10
asc testflight crashes list --app "APP_ID" --build-id "BUILD_ID" --sort -createdDate --limit 10
asc testflight crashes list --app "APP_ID" --device-model "iPhone16,2" --os-version "18.0"
asc testflight crashes list --app "APP_ID" --paginate
```

Feedback:

```bash
asc testflight feedback list --app "APP_ID" --sort -createdDate --limit 10
asc testflight feedback list --app "APP_ID" --sort -createdDate --limit 10 --include-screenshots
asc testflight feedback list --app "APP_ID" --build-id "BUILD_ID" --sort -createdDate
asc testflight feedback list --app "APP_ID" --paginate
```

Performance diagnostics:

```bash
asc builds info --app "APP_ID" --latest --platform IOS
asc builds list --app "APP_ID" --sort -uploadedDate --limit 5
asc performance diagnostics list --build-id "BUILD_ID"
asc performance diagnostics list --build-id "BUILD_ID" --diagnostic-type "HANGS"
asc performance diagnostics view --id "SIGNATURE_ID"
asc performance download --build-id "BUILD_ID" --output ./metrics.json
```

Diagnostic types: `HANGS`, `DISK_WRITES`, `LAUNCHES`.

Resolve IDs with `asc apps list --name "AppName"`, `asc apps list --bundle-id "com.example.app"`, or `export ASC_APP_ID="APP_ID"`.

## Summary

Report the relevant counts, signatures, versions, devices and changes over
time. Identify builds only when the evidence includes them. CLI defaults are
TTY-aware: interactive terminals use tables, while pipes, files, and CI use
JSON. Pass `--output json` explicitly for automation, use table/markdown for
quick human review, `--paginate` for full analysis, and `--pretty` for JSON
debugging. Report the sampled time window and pagination coverage. A partial page or delayed report cannot establish that the issue is resolved.
