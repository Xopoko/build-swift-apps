# App Store Connect operations

- For local work use supplied artifacts. Skip account checks unless a
  remote result is needed. A dry run can still contact Apple, read private
  data or write local files. Keep these effects within the requested scope.
- Read the installed subcommand's `--help` for current flags and side effects.
  Prefer a project tool whose behavior you have inspected. If `asc` is missing,
  complete applicable offline work and mark remote checks unverified.
- Identify the account, app, platform and exact resource IDs. Resolve ties
  before any write. List the current state and preview the smallest change.
  Prefer a verified non-mutating preview. Treat `asc builds upload --dry-run`
  as a write because it can reserve a build upload in App Store Connect.
- Execute only the effects the user authorized. A CLI `--confirm` flag is a
  mechanism to execute a write. Approval comes from the user's request.
  Uploading, distributing to testers, submitting for review, releasing publicly
  and cancelling are separate actions. Check for automatic release or
  notification settings before an action that can trigger them.
- After a write, read back the targeted resource. If a timeout or partial
  result leaves the outcome unclear, reconcile before retrying. Preserve
  existing approvals and limits across retries and handoffs.
- Keep secrets, signed URLs, personal data and complete responses out of
  shared reports. Report the exact target, observed state, evidence IDs,
  pending items and smallest remaining step. Distinguish a local check,
  a successful request and a verified state change.
