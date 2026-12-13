# Troubleshooting a release

Match the exact artifact or remote item before retrying. Keep the
[authorized endpoint](../../../shared/asc/operations.md) in effect during repairs.

| Failure | Check before taking action |
| --- | --- |
| Missing Terms of Use or privacy details | Inspect [published metadata and URLs](metadata-compliance.md) in the affected locale. A successful HTTP response alone cannot establish that the page is correct. |
| Encryption question on each upload | Compare the archived Info.plist with the [owner's confirmed declaration](metadata-compliance.md#encryption). Leave unknown answers unresolved. |
| Blocked by an existing review submission | Read the rejection and [repair the existing items](app-store-connect-api.md#old-submission-blocks-new-submission) when possible. Cancellation and resubmission are separate actions. |
| Upload accepted but build unavailable | Check delivery by UUID and [processing by build ID](../../appstore-build-monitor/SKILL.md). Inspect processing errors before any rebuild. |
| Signing or profile mismatch | Compare [actual signed entitlements](signing-and-provisioning.md) and profile details per target. Check expiry, team, App ID prefix and signing identity before replacing anything. |
| Incorrect runtime configuration | Inspect exported resources for the intended environment. A binary change needs a fresh build and validation. |
| Incomplete screenshots | Check the locale, required device families, [final files](../../appstore-screenshot-validator/SKILL.md), upload order and processing state. |
| Missing API capability | Check the current CLI and schema. Use an authorized web session when available or report the specific unverifiable step. |

A metadata-only correction can often reuse the existing valid build.
Check the actual review message before choosing between a listing edit
and a binary change. Verify the resulting state after each authorized repair.
