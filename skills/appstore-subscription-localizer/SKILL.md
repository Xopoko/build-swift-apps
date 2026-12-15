---
name: appstore-subscription-localizer
description: "Localize subscription group, subscription and in-app purchase (IAP) display names and descriptions."
---

# App Store Subscription Localizer

Draft or translate from supplied copy without credentials. Keep product IDs
and internal reference names unchanged. Return the proposed display text,
character counts and unresolved fields by product and locale. Check
[IAP field limits](https://developer.apple.com/help/app-store-connect/reference/in-app-purchases-and-subscriptions/in-app-purchase-information)
(2-30 characters for the display name, at most 45 for the description) and
[subscription and group rules](https://developer.apple.com/help/app-store-connect/reference/in-app-purchases-and-subscriptions/auto-renewable-subscription-information)
separately. For listing copy use `appstore-metadata-localizer`.

Use `appstore-pricing-planner` for price points, availability, or schedules. Use `appstore-revenuecat-sync` when the work also maps ASC products to RevenueCat offerings or entitlements.

## Live comparison or update

Follow [ASC operations](../../shared/asc/operations.md). Use the
[version-scoped commands](references/appstore-subscription-localizer.md)
with the selected account and existing products.

1. Resolve the product or group, its editable version ID and any existing localization IDs. Product, subscription group, IAP and App Store versions each have separate IDs. If no editable version exists, report that prerequisite before any write.
2. List existing localizations before creating anything. Compare actual fields even if the CLI skips a duplicate.
3. Skip locales that already exist unless the user asked to update.
4. Review the diff by product and locale. Stop here for a comparison.
5. Write only authorized locales and fields. Record failures by product and locale. Verify the resulting values with the matching list command before retrying.
