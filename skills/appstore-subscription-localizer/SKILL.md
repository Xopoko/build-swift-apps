---
name: appstore-subscription-localizer
description: "Localize subscription group, subscription and in-app purchase (IAP) display names and descriptions."
---

# App Store Subscription Localizer

Use for subscription/IAP display names and descriptions, not general App Store metadata (`appstore-metadata-localizer` owns that).

Use `appstore-pricing-planner` for price points, availability, or schedules. Use `appstore-revenuecat-sync` when the work also maps ASC products to RevenueCat offerings or entitlements.

## Preconditions

- `asc auth login` or `ASC_*` env vars.
- `APP_ID`, group/subscription/IAP IDs resolved.
- Products already exist.

## Workflow

1. Resolve the product or group, its editable version ID and any existing localization IDs. Product, subscription group, IAP and App Store versions each have separate IDs. If no editable version exists, report that prerequisite before any write.
2. List existing localizations before creating anything; duplicate locale creates fail.
3. Skip locales that already exist unless the user asked to update.
4. Preserve product IDs and brand names. Honor supplied per-locale copy. Translate display names from the source when requested. Review the diff by product and locale.
5. Pass `--description` only when supplied, usually for IAP localizations.
6. Write only the authorized locales and fields. Record failures by product and locale. Verify the resulting values with the matching list command before retrying.

## References

- `references/appstore-subscription-localizer.md` for supported locales and detailed resolve, list, create, update, and batch rules.
