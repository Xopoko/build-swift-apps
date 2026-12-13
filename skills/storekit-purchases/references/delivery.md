# Verify, deliver and reconcile

For a StoreKit-owned app, route a direct purchase success, unfinished
transactions and updates through a single fulfillment service. For example

```swift
import StoreKit

enum DeliveryError: Error { case verification }

func deliver(
    _ result: VerificationResult<Transaction>,
    commit: @Sendable (Transaction) async throws -> Void
) async throws {
    guard case .verified(let transaction) = result else {
        throw DeliveryError.verification
    }
    try await commit(transaction)
    await transaction.finish()
}
```

The commit must validate product, environment, customer binding and current
state, handle reversals and persist delivery or a verified prior delivery.
[Finish](https://developer.apple.com/documentation/storekit/transaction/finish%28%29)
only after durable fulfillment. On failure retain retryable work. A crash
between commit and finish can repeat the event. Test this boundary explicitly.

| Product | Evidence for access |
| --- | --- |
| Consumable | Credit the purchased quantity once per transaction ID. Commit ledger and balance atomically. Restore remaining balance from the app's durable account data. |
| Non-consumable or lifetime | Derive access from the verified owned IDs. Remove revoked or refunded grants and preserve other independent grants. |
| Auto-renewable | Evaluate verified group status, active level, upgrades and billing grace. Cancellation of renewal alone leaves paid time intact. Billing retry alone cannot prove access after expiration. |
| Non-renewing | Calculate the purchased access window from verified history and the app's duration rules. Test expiration and overlapping purchases. |

Use transaction ID for duplicate credits. Original transaction ID identifies
a subscription chain across renewals. A refund or revocation can change the
state of a previously seen ID. Reconcile it even when the initial grant was
already recorded. Avoid revoking a valid alternative subscription or lifetime
grant based on a single expired transaction.

Verify signed data and account association at the owning trust boundary.
If the backend owns delivery, wait for an idempotent acknowledgement.
On connectivity failures preserve pending state, then reconcile out-of-order
events with the latest verified status. Never trust a client preference as
purchase proof. [Apple transaction documentation](https://developer.apple.com/documentation/storekit/transaction)
covers the target SDK and available fields.
