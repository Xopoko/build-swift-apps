---
name: appstore-release-planner
description: "Give a read-only App Store release go/no-go decision, first-submission blockers and next steps."
---

# App Store Release Planner

Give a read-only decision for the named app, platform and version. Report
**ready**, **blocked** or **unverified** with the evidence behind that
decision. Distinguish readiness to stage from readiness to submit.

## Evidence

1. Match app, version and build by ID. Inspect processing state, attachment,
   delivery mode, review items and any existing submission. Check the target
   release setting, especially automatic release after approval.
2. Use the [readiness checks](../appstore-review-readiness/references/appstore-review-readiness.md#readiness-checks)
   as needed. Capture strict validation findings and coverage gaps. When
   credentials are unavailable, check local artifacts and state what remains
   unverified. A clean local preflight cannot establish remote readiness.
3. Check required metadata and screenshots, review details and demo access,
   age rating, rights, privacy, encryption, pricing and availability. For
   digital goods and Game Center verify the applicable review items.

## First-Submission Blockers

- Availability missing: public edit commands may work after initial availability exists; bootstrap can require an experimental web-session or manual ASC action.
- Subscriptions ready but not attached to first review: later reviews can use public subscription review paths; first review attachment can require an experimental web-session or manual ASC action.
- IAP review readiness: public IAP validation/submission paths cover most cases; selecting IAPs with the first app version can require an experimental web-session or manual ASC action.
- Check whether Game Center records and applicable component versions are included in the review items.
- App Privacy: public API cannot fully prove publish state; use read-only evidence from an authorized web session or manual App Store Connect confirmation.
- Check whether a reviewer needs demo access and whether it is available. Keep credentials out of the report.

Call out all `asc web ...` commands as experimental web-session escape hatches.

## Decision

List blockers and unknowns by impact, identify the smallest next check or
repair and name the owner. For actionable review steps use
`appstore-review-readiness`. For an end-to-end release use
`appstore-release-director`. Do not stage, publish, submit or cancel during
planning.
