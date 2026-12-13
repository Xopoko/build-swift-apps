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
4. For requested product checks use [compliance evidence](../appstore-compliance-auditor/SKILL.md).
   Match the release candidate with the scan and tested build. Surface
   blockers, missing privacy evidence and untested reviewer paths separately.
   Confirm that the targeted submission has no unintended event or product items.

If the release review includes Xcode hardening, use the
[read-only settings audit](../xcode-project-auditor/SKILL.md). Distinguish
project security goals from App Store submission requirements.

## First submission and new product types

- Inspect `asc pricing availability view --app "APP_ID"`. If availability
  is absent, check `asc pricing availability create --help` for initialization
  options. A permissions error alone cannot establish missing availability.
- Check [which product versions belong in the same submission](../appstore-review-readiness/references/appstore-review-readiness.md#digital-goods).
  A first item of a given type can require a new app version even for an
  established app. Check actual draft membership and any Game Center items.
- Verify published App Privacy answers and reviewer access where applicable.
  If the API lacks evidence, use an authorized App Store Connect session
  or report the gap. Keep credentials and demo account details private.

## Decision

List blockers and unknowns by impact, identify the smallest next check or
repair and name the owner. For actionable review steps use
`appstore-review-readiness`. For an end-to-end release use
`appstore-release-director`. Do not stage, publish, submit or cancel during
planning.
