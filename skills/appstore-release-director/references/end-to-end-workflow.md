# Resume or start an iOS release

Identify the requested endpoint and exclusions. Start with the project's
existing workflow and current revision. Inspect the owning workspace or
project, scheme, signed targets, version source and release configuration.
Edit the generator inputs for a generated project.

## Decide where to resume

Check existing private records against the [current store state](app-store-connect-api.md).
Match team, app, platform, version and build number. A delivery UUID, a
build ID and a review submission ID identify different stages.

| Evidence | Next step within scope |
| --- | --- |
| A review item is pending or rejected | Check the message, draft membership and release setting before any resubmission |
| A valid build already contains the intended change | Reuse that build for metadata, beta or review work |
| Upload started, outcome unclear | Query the delivery and [build state](../../appstore-build-monitor/SKILL.md) before considering another upload |
| An archive or IPA is available | Verify its source revision, target, signature and [preflight](build-upload-submit.md#preflight) |
| The binary needs rebuilding | Resolve numbering and [signing](signing-and-provisioning.md), then [test and export](build-upload-submit.md) |

Check [metadata and compliance](metadata-compliance.md) early for a review
request. Leave unrelated store settings alone for local export or beta work.

## Record the result

Keep artifacts and logs in a private directory outside the repository.
Update a project handoff only when requested or part of the existing
workflow. Record the last verified stage, revision, version and build,
artifact path and checksum, relevant IDs, blockers and next check.
Preserve the user's stopping point on retries. Exclude credentials,
personal information and raw responses from shared reports.
