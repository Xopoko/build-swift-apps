# Xcode UI Test Playbook

## Quick start

```bash
RESULT_DIR="$(mktemp -d)" || exit 1
xcodebuild test -project "MyApp.xcodeproj" -scheme "MyApp" \
  -destination "platform=macOS" \
  -only-testing:"MyAppUITests/MyAppUITests/testHappyPath" \
  -resultBundlePath "$RESULT_DIR/Test.xcresult"
```

Use `-workspace` for a workspace. For iOS tests, choose the Simulator
destination by UDID. Use `XCUIApplication.launchEnvironment` for any test
fixtures already supported by the project.

For intermittent failures, add `-test-iterations 5` when supported. Add
`-test-repetition-relaunch-enabled YES` to investigate shared runner state.
This restarts the test runner process between iterations. It does not reset
the app's persisted data. Compare the same conditions before and after the
change and keep each run's result bundle.

## Focus and window activation

For missing key windows and misdirected keystrokes, wait for
`app.wait(for: .runningForeground, timeout: ...)` and the intended window
or control before sending input. Use `app.activate()` when the test needs
to bring the app back to the foreground.

## Input stability (TextEditor/custom inputs)

- Seed long text as a fixture when typing is outside the test scope.
- For input tests, focus the specific field, type the text, and assert its value.

## Deterministic wait conditions

Wait for the observable result of the action. For example, on a fresh
cart screen where the receipt is initially absent, verify that checkout
becomes actionable and tapping it shows the receipt.

```swift
let checkout = app.buttons["cart.checkout"]
let ready = NSPredicate(format: "exists == true AND hittable == true AND enabled == true")
let available = XCTNSPredicateExpectation(predicate: ready, object: checkout)
guard XCTWaiter.wait(for: [available], timeout: 5) == .completed else {
    XCTFail("Checkout never became actionable")
    return
}
checkout.tap()
XCTAssertTrue(app.staticTexts["receipt.total"].waitForExistence(timeout: 5))
```

Use the identifiers and element types exposed by the app. A control may
exist while an overlay blocks interaction. Check for error and loading
states before increasing timeouts.

On failure, retain the `.xcresult` and relevant application logs. Add an
`XCTAttachment` for a screenshot when the result bundle lacks the state needed
to diagnose the interaction.
