# Reproduce purchase transitions

- For local Xcode testing use an isolated test scheme with the intended
  `.storekit` catalog selected in Run options. Match product IDs, types,
  group levels and durations. For automated tests include the configuration
  in the test bundle and import StoreKitTest in the test target only.
- Create an [SKTestSession](https://developer.apple.com/documentation/storekittest/sktestsession)
  using the configuration resource's base name. Serialize tests that share
  the store and isolate their app storage. Clear transactions only in the
  disposable local session. For a seeded purchase test

```swift
import StoreKitTest

@MainActor
func withTestPurchase(
    configuration: String, productID: String,
    checkAccess: () async throws -> Void
) async throws {
    let store = try SKTestSession(configurationFileNamed: configuration)
    store.resetToDefaultState()
    store.clearTransactions()
    store.disableDialogs = true
    defer {
        store.clearTransactions()
        store.resetToDefaultState()
    }
    _ = try await store.buyProduct(identifier: productID)
    try await checkAccess()
}
```

Start the purchase listener before the action. In `checkAccess` await a
bounded change in actual app access. Assert initial and final state. A
seeded purchase cannot prove the button, system sheet or cancel path.
For crash recovery keep the same session and persistent ledger across the
simulated failure and restart. Inject a failure after saving and before
finish, reopen the ledger and redeliver the original transaction. Calling
this example twice clears the history needed to reproduce the bug.

| Exercise | Verify |
| --- | --- |
| Pending Ask to Buy, approval and decline | No access while pending, one grant on approval, no grant on decline |
| Duplicate update, offline delivery, relaunch | Retry finishes without a duplicate credit |
| Forced renewal, upgrade, expiration | Correct tier and dates across the group |
| Grace period, billing retry, recovery | Access follows verified status and returns after recovery |
| Refund, revocation, restore | Recompute access including any independent lifetime grant |

Use session controls available in the active SDK or Xcode's transaction
manager. Inject deterministic failures into the app's ledger and verification
boundary. For real product metadata, account flows and server notifications
use an authorized Sandbox tester and matching environment with local StoreKit
configuration disabled. Avoid production purchases. Run focused tests and
[verify the result bundle](../../../shared/test-plans.md).
