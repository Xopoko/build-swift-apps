---
name: appstore-release-director
description: "Coordinate a multi-stage iOS release from source and signing through upload, TestFlight or App Review."
---

# App Store Release Director

Use this for releases that span multiple stages. For an assessment alone use
`appstore-release-planner`. For a single operation use its focused skill.
Read just the reference for the current stage.

## Establish the endpoint

Identify the requested stopping point and exclusions. Use
[ASC operations](../../shared/asc/operations.md) for live changes. A request
to prepare a release can end with local evidence and a list of blockers.
Retain existing approvals when resuming and reconcile live state before
repeating work.

## Work from the first unresolved stage

1. [Discover the project and any prior handoff](references/end-to-end-workflow.md).
   Find the owning manifest, workspace or project, scheme, platform, bundle
   ID, version, build and source revision. For an open [Xcode workspace](../../shared/xcode-mcp.md#workspace)
   compare the active scheme with the actual archive scheme. Preserve user edits.
2. [Check signing](references/signing-and-provisioning.md) for every signed
   target. Reuse valid identities and profiles. Keep secrets outside git.
3. [Inspect ASC](references/app-store-connect-api.md) for the account, app,
   editable version, build numbers and existing submissions. Check
   [metadata and compliance](references/metadata-compliance.md) against the
   actual app, SDKs and current Apple requirements. Leave unknown privacy,
   rights, business and encryption answers for the owner.
4. [Test, archive and export](references/build-upload-submit.md). For manual
   signing use `python3 scripts/make_export_options.py --help` relative to this
   skill. Use `python3 scripts/appstore_preflight.py --help` to compare the
   archive with the IPA, record its checksum and optionally check public URLs.
   For release audits run the [compliance checks](../appstore-compliance-auditor/SKILL.md)
   against these exact products. Resolve structural failures before upload.
   Record runtime or declaration gaps separately. For private device
   delivery follow [Ad Hoc distribution](../appstore-archive-uploader/SKILL.md#ad-hoc-distribution)
   and stop there. Apple upload validation is a separate check.
5. For an authorized upload use `appstore-archive-uploader`. Track processing
   by build ID with `appstore-build-monitor`. Use `appstore-testflight-coordinator`
   for beta distribution and `appstore-review-readiness` for review actions.
   [Diagnose failures](references/troubleshooting.md) before repeating a step.

## Close or hand off

Report app, version/build, verified stages, checks run, archive/IPA location
and hash, delivery/build/submission IDs where available, unresolved blockers
and next check. Preserve the requested stopping point. Keep raw logs private.
