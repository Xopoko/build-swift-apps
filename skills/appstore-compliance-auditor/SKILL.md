---
name: appstore-compliance-auditor
description: "Audit App Review risks in an Apple app, privacy manifests, SDKs, usage descriptions, behavior and accessibility claims. Investigate guideline violations against the actual build."
---

# App Review compliance audit

Work read-only. Match the app, platform, version, build, source revision,
distribution channel and storefronts. Scope a narrow question to the relevant
checks. For ASC submission state or a rejection response use
[review readiness](../appstore-review-readiness/SKILL.md). For an overall
go/no-go use [release planning](../appstore-release-planner/SKILL.md).

## Inspect the product

For local evidence run the [offline scanner](scripts/audit.py) from this
skill with Python 3.9+. Supply one .app, .xcarchive or .ipa. Optionally add
the matching export and the main target's production source directory.

```bash
python3 scripts/audit.py "$ARCHIVE" --export "$IPA" --source "$SOURCE_DIR"
```

Read stdout as JSON. Exit 1 means a structural blocker, 2 an incomplete
scan, 0 no detected local blockers. Keep findings and coverage gaps even on
exit 0. The main executable check verifies the declared path and a nonempty
file. Check binary architecture, launch and signing separately. Store reports privately. Without a build inspect the available
sources and explicitly leave shipping behavior unverified.

- Check the [privacy and signing evidence](references/product.md) for each
  target. Source signals are first textual matches and can occur in comments,
  tests or excluded code. Confirm the compiled path and owner before filing
  an issue. The scanner omits symlinks, dependencies in skipped directories,
  binaries and localized strings.
- For a full audit [rank reproducible UX findings](../../shared/swiftui/ux-review.md)
  and follow [the applicable user journeys](references/journeys.md).
  Use the selected build or identify the exact differences in a Simulator
  build. Keep production data and accounts intact.
- Compare public claims, review instructions and the
  [listing](../appstore-release-director/references/metadata-compliance.md)
  to what actually shipped. Use the current
  [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
  and linked platform requirements. Record the section, URL and lookup date
  for policy findings. Mark uncertain applicability or offline rules unverified.

## Report

Group findings as blocker, warning, unverified or passed. For each give
the specific file or screen, observed evidence, rule, smallest fix and
retest. Distinguish a failed check from an unavailable check. For CI retain
the scanner's exit code and JSON alongside the separate runtime and ASC
findings. Never infer approval from a clean scan. Redact personal data,
local paths and credentials. Do not edit declarations, send replies or
submit as part of an audit.
