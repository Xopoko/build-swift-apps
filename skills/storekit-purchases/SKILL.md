---
name: storekit-purchases
description: "Implement, debug and test in-app purchases, paywalls, entitlements, renewals, refunds and restore with StoreKit 2 and StoreKitTest."
---

# StoreKit purchases

Identify the product type, platform minimum, account boundary and source
of truth. Follow the existing backend or purchase SDK when it owns
fulfillment. Avoid installing a second transaction consumer. For catalog
changes choose the [store operation](../build-swift-apps/references/release.md).
Keep local tests, Sandbox and production evidence separate.
For sandbox testing on a physical iPhone, consult
[iPhone Developer Settings](../iphone-developer-settings/SKILL.md)
and run `--recover` on that phone before each test. Keep account actions
outside temporary settings and leave the account untouched unless requested.

## Purchase and access

1. Load `Product.products(for:)` and compare returned IDs against the
   requested set. Use StoreKit display prices and localized periods.
   Distinguish loading, unavailable products, offline errors and eligibility.
   Check `ProductView`, `StoreView` or `SubscriptionStoreView` against the
   deployment target before adding a custom purchase button.
2. Start one long-lived `Transaction.updates` listener at launch. Reconcile
   `Transaction.unfinished` and [current entitlements](https://developer.apple.com/documentation/storekit/transaction/currententitlements)
   on startup. Recompute after changes and account switches. Prevent stale
   async results from restoring a previous user's access.
3. For custom purchase UI initiate the purchase from the active presentation
   context. Route success and listener events through the same
   [verification and delivery path](references/delivery.md). Pending grants
   nothing until approved. Treat user cancellation as a normal exit.
   Surface retryable failures without automatically initiating a second charge.
4. For explicit restore use `AppStore.sync()` from a user action, handle
   authentication and rebuild access. Avoid prompting on ordinary launch.
   Verify the restored feature and persistence after relaunch.

Use [StoreKit Test](references/testing.md) to reproduce transitions without
real payments. Report the environment, tested product types, resulting
access and unverified server or storefront behavior. Keep transaction
payloads, receipts and identifiers private.
