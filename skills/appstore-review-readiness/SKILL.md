---
name: appstore-review-readiness
description: "Run asc review checks, stage a version, submit for review, investigate a rejection or cancel a submission."
---

# App Review Submission

For a go/no-go decision alone use `appstore-release-planner`. For a status
request read the target submission, report its current state and stop.
Follow [ASC operations](../../shared/asc/operations.md) before live changes.
See [commands by stage](references/appstore-review-readiness.md) as needed.

1. Match the app, platform, version, build and any open submission. Inspect
   processing, build attachment, release settings and existing review items.
   Prefer explicit IDs. For macOS use `MAC_OS` where supported.
2. Run `asc validate` and inspect coverage warnings. Separate blockers,
   warnings and unverified checks. Confirm any missing privacy, rights or
   encryption facts with the owner. Never guess legal answers to clear a check.
3. For an attachment alone use `asc versions attach-build`. For requested
   staging preview `asc release stage`, including version creation, metadata
   and the exact build. Check the resulting state even on validation failure.
   For [digital goods](references/appstore-review-readiness.md#digital-goods)
   verify product and group versions in the same draft.
4. Submit only the authorized items for the selected version. Reuse an
   existing review submission where possible. After rejection inspect the
   message and rejected items first. Use the
   [response workflow](references/appstore-review-readiness.md#investigate-a-rejection). Cancel only on an explicit cancellation
   request for the identified submission.
5. Verify the resulting submission and item states. For an explicit watch
   request use [bounded monitoring](references/appstore-review-readiness.md#monitor-and-recover). Report IDs, observed
   changes, pending decisions and anything that could not be verified.
