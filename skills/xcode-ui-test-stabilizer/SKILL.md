---
name: xcode-ui-test-stabilizer
description: Write or stabilize Xcode UI tests with XCUIApplication, accessibility identifiers and bounded waits.
---

# Xcode UI Test Stabilizer

Use the project's UI test target, scheme, test plan and destination on a
Mac. Start with the user-visible outcome that would prove the flow worked.

Use [device inspection](../../shared/xcode-runtime.md#device-input) to
locate the relevant element when helpful. Rerun the actual UI test via
[`RunSomeTests`](../../shared/test-plans.md#xcode-mcp) or the original runner.
A successful manual tap leaves the test unverified.

1. For a failure, inspect the existing screenshot, logs and test activity.
   Reproduce the smallest failing case. Separate app behavior from focus,
   input, window activation and fixture failures.
2. Seed prerequisites outside the behavior under test. Exercise real input,
   permissions, persistence or window behavior when those are the goal.
3. Scope stable accessibility identifiers to the intended window or row.
   Establish the initial value so a stale result cannot pass. Wait for
   the control to become actionable, perform the input and
   [verify the outcome](../../shared/swiftui/verification.md) within a bounded timeout.
   Keep a screenshot or activity trace on failure.
4. Repeat under the original conditions. Preserve failed attempts and
   verify the requested tests ran. Report the command, run count, failures,
   changed behavior and unresolved flakiness.

Use the [UI test playbook](references/ui-e2e-playbook.md) for wait patterns.
For a new Xcode run with a known selector, [verify the result bundle](../../shared/test-plans.md)
in the same invocation. For existing evidence, [query it directly](../../shared/build-evidence.md).
