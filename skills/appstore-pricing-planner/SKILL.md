---
name: appstore-pricing-planner
description: "Plan subscription and IAP prices, regional availability, CSV imports and price schedules by territory."
---

# App Store Pricing Planner

Use current `asc` pricing families to inspect, dry-run, apply, and verify regional subscription/IAP prices.

For an offline plan, work from supplied snapshots and label missing evidence.
For current state, resolve the team, app, product, territory, billing plan
and price point IDs. Use `asc pricing territories list --paginate` as needed.

1. Compare proposed prices and availability with existing schedules, base
   territory, local currencies, start dates and existing subscriber treatment.
   Confirm any ambiguous billing plan or date before applying changes.
2. Preview imports with `--dry-run`. Check resolved price points and all
   affected rows. A planning request ends with the diff and unknowns.
3. For expressly authorized changes follow [ASC operations](../../shared/asc/operations.md).
   Re-read each affected schedule before retrying partial imports. Report
   planned, applied, failed and still-unverified territories separately.

## References

- `references/appstore-pricing-planner.md` for detailed subscription setup, IAP setup, CSV import, manual override, availability, and schedule commands.
