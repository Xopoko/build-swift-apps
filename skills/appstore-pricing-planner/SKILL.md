---
name: appstore-pricing-planner
description: "Plan subscription and IAP prices, regional availability, CSV imports and price schedules by territory."
---

# App Store Pricing Planner

Use current `asc` pricing families to inspect, dry-run, apply, and verify regional subscription/IAP prices.

## Preconditions

- `asc auth login` or `ASC_*`.
- App/product IDs resolved; pass `--app` or use `ASC_APP_ID`.
- Read the configured base territory. Resolve any ambiguity before drafting changes.
- Run `asc pricing territories list --paginate` if territory IDs are unknown.

## Workflow

1. Resolve app, subscription, IAP, territory, and price point IDs before planning mutations.
2. Inspect summaries and price lists first, especially the base territory and high-revenue localized territories.
3. For PPP or regional bulk changes, prepare CSV with required `territory` and `price`; optional fields include `currency_code`, `start_date`, `preserved`, `preserve_current_price`, and `price_point_id`.
4. Dry-run broad subscription CSV imports before applying.
5. Show current and proposed prices, currencies, territories, dates, availability and existing subscriber treatment. Follow [ASC operations](../../shared/asc/operations.md) only for explicitly authorized changes. Verify the affected schedules and report partial results.
6. Expect propagation delay in App Store Connect/storefronts. Older `asc subscriptions prices ...` paths may exist, but the `pricing` family is canonical.

## References

- `references/appstore-pricing-planner.md` for detailed subscription setup, IAP setup, CSV import, manual override, availability, and schedule commands.
