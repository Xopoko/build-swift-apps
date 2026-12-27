---
name: xcode-ui-test-stabilizer
description: Write or stabilize Xcode UI tests with XCUIApplication, accessibility audits, stable identifiers and bounded waits.
---

# Xcode UI Test Stabilizer

Use the project's UI test target, scheme, test plan and destination on a
Mac. Start with the user-visible outcome that would prove the flow worked.

For live UI tests on a physical iPhone, consult
[iPhone Developer Settings](../iphone-developer-settings/SKILL.md).
Before each test use `--recover` on the selected phone or wrap the test
with `--temporary` only for controls needed by that scenario.
When control fails before the first tap, distinguish UI automation
permission from launch, pairing and lock state before changing waits.

Use [device inspection](../../shared/xcode-runtime.md#device-input) to
locate the relevant element when helpful. Rerun the actual UI test via
[`RunSomeTests`](../../shared/test-plans.md#xcode-mcp) or the original runner.
A successful manual tap leaves the test unverified.

1. For a failure, inspect the existing screenshot, logs and test activity.
   For a result bundle, read its first failure and [export failure
   screenshots](../../shared/build-evidence.md#result-bundles) after its
   runner exits. Reproduce the smallest failing case. Separate app behavior from focus,
   input, window activation and fixture failures.
2. Seed prerequisites outside the behavior under test. Exercise real input,
   permissions, persistence or window behavior when those are the goal.
3. Scope stable accessibility identifiers to the intended window or row.
   Establish the initial value so a stale result cannot pass. Wait for
   the control to become actionable, perform the input and
   [verify the outcome](../../shared/swiftui/verification.md) within a bounded timeout.
   Keep a screenshot or activity trace on failure.
4. Repeat under the original conditions, including parallel worker
   settings. For a suspected order effect, compare one serial run. Report results per scenario and
   destination. Carry interrupted checks and unconfirmed settings forward
   even if a different suite passes. A launch override alone only proves
   behavior under that override.

Use the [UI test playbook](references/ui-e2e-playbook.md) for wait patterns.
For a new Xcode run with a known selector, [verify the result bundle](../../shared/test-plans.md)
in the same invocation. For existing evidence, [query it directly](../../shared/build-evidence.md).

## Accessibility audits

Check SDK and runtime availability. In a UI test on the main actor, wait
for the specific screen before [auditing it](https://developer.apple.com/documentation/accessibility/performing-accessibility-audits-for-your-app).
For example, with a launched iOS app and the actual checkout identifier

```swift
guard #available(iOS 17.0, *) else { throw XCTSkip("Requires iOS 17") }
guard app.buttons["checkout"].waitForExistence(timeout: 5) else {
    XCTFail("Checkout did not load")
    return
}
try app.performAccessibilityAudit()
```

Repeat at each material state including errors, sheets and large text.
Inspect contrast, labels, clipping, hit regions and reading order. Keep
the issue and screenshot for each failure. Scope any justified suppression
to one known issue and element. Check VoiceOver navigation and Reduce Motion
separately before evaluating [store claims](../appstore-compliance-auditor/references/journeys.md#accessibility).
