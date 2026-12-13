---
name: appstore-revenuecat-sync
description: "Audit or reconcile App Store products with RevenueCat entitlements, offerings and packages."
---

# RevenueCat catalog sync

Compare the two catalogs before changing either one. Match the Apple team,
app, bundle ID and platform to the RevenueCat project and app. Resolve
tool names and parameters from the connected server's
[tool schemas](https://www.revenuecat.com/docs/tools/mcp/tools-reference).
Use existing [OAuth or API v2 access](https://www.revenuecat.com/docs/tools/mcp/setup)
with the needed permissions. If a side is unavailable, compare supplied
snapshots and flag unverifiable drift.

## Audit

Read all relevant pages on both sides. For ASC use the following reads
or a supported RevenueCat live store read such as `get-product-store-state`.

```bash
asc subscriptions groups list --app "APP_ID" --paginate --output json
asc subscriptions list --group-id "GROUP_ID" --paginate --output json
asc iap list --app "APP_ID" --paginate --output json
```

Within the selected app match ASC `productId` to RevenueCat `store_identifier`.
Check product type, entitlement access, offering and package membership.
Distinguish a missing product from a mismatched app, incomplete pagination
or an intentional exclusion. Report the diff per product. Stop here for
an audit. Creating a remote draft plan is itself a write.

## Apply authorized changes

Follow [ASC operations](../../shared/asc/operations.md). Separate store
creation, catalog registration, access grants and offering changes.

- `create-product` registers a RevenueCat product only. For missing ASC
  products use one authorized path, either the project's ASC tools or a
  supported store-state plan. Check the exact diff before applying a plan.
  Apply queues work asynchronously. Recheck the plan and the actual store
  before retrying or registering a product separately.
- Use the resulting product IDs for authorized entitlement and package
  attachments. Preserve existing eligibility and access rules. A consumable
  coin pack and a lifetime unlock can require different treatment even if
  both appear in the same offering.
- Re-read the affected products and attachments. Stop dependent actions
  after failure. Report verified changes, partial writes and outstanding
  IDs for each catalog.
