# App Store Connect evidence

Use an inspected project script, the installed `asc` CLI or an authorized
App Store Connect session. Follow [ASC operations](../../../shared/asc/operations.md).
For authentication and command discovery see [the CLI guide](../../appstore-connect-cli/SKILL.md).

- [Resolve app, version, build and submission IDs](../../appstore-connect-cli/references/resolve-ids.md).
  Match editable state, platform and marketing version. Record the existing
  build relationship before an authorized replacement.
- For changes to listings, inspect the [metadata diff](../../appstore-metadata-sync/references/appstore-metadata-sync.md)
  and [compliance evidence](metadata-compliance.md). App-info and version
  fields have separate owners.
- Check [readiness and review items](../../appstore-review-readiness/references/appstore-review-readiness.md).
  A status request ends with the observed state. For a submission, verify
  the processed build ID and every draft item, including product versions
  and subscriptions. Confirm the resulting submission and item states.

## Old Submission Blocks New Submission

If a previous rejected or incomplete review submission blocks a new one:

1. Query current review submissions for the app.
2. Inspect all submitted items and read the review message. Follow Apple's
   [resolution steps](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/manage-a-submission-with-unresolved-issues/)
   to correct rejected items within the existing submission when possible.
3. [Cancellation](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/remove-a-submission-from-review)
   removes the submission from the queue. Require explicit authorization for it.
4. Re-read state after each authorized change. Create a replacement only if
   needed and within scope. Verify items before any resubmission.

Do not keep adding new review items to an obsolete submission unless that is exactly what Apple expects for the current state.

## Resolution Center

App Review messages and Resolution Center threads may not be fully available through API-key tooling. If the user asks to read the issue:

- Check App Store Connect API state first.
- Check email text if provided.
- If API does not expose the message, state that web UI or Apple ID auth is required.
- Reference the issue ID and redact sensitive review details from shared reports.
