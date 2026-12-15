---
name: tuist-flaky-test-stabilizer
description: Use Tuist Test Insights, case IDs and repeated runs to reproduce and fix flaky tests.
---

# Tuist Flaky Test Stabilizer

Use the configured project and supported commands from `tuist test case --help`.
For a discovery request, start with `tuist test case list --flaky --json`.
Without access, use supplied results or local runs.

## Compare runs

Set `CASE_ID` to the UUID or `Module/Suite/TestCase` (`Module/TestCase`
for a case without a suite). Extract the ID from a case URL if needed.
Use the [case run history](https://tuist.dev/en/docs/cli/test/case/run/list)
to identify both passing and failing examples. Select `RUN_ID` from a
specific case run, distinct from the test session ID.

```bash
tuist test case show "$CASE_ID" --json
tuist test case run list "$CASE_ID" --json
tuist test case run show "$RUN_ID" --json
```

Both lists are paginated. Use `--page` and `--page-size` to cover the
comparison window and check for repeated IDs across pages.
Compare revision, runner, plan, parallelism and failure location. Check
retry sequences and crashes. A filter such as `--flaky` selects a subset,
so use the reported rate and sample size or a complete comparable window.
Keep quarantine settings and assertion strength intact.

For a local [Xcode rerun](../../shared/test-plans.md#xcode-mcp), map the
Tuist case to the generated test target and discovered Xcode identifier.
Keep the original Tuist case ID for historical comparisons.

## Reproduce and verify

On the build Mac match the original scheme, test plan and destination.
Resolve `TEST_ID` independently from the Xcode runner. When supported,
use `xcodebuild test` with `-enumerate-tests -test-enumeration-style flat`
and matching selection options. A Tuist UUID is not an Xcode selector.

Set a bounded `ITERATIONS` based on duration and observed frequency.
For a named plan, add `-testPlan "$TEST_PLAN"` to the command.

```bash
xcodebuild test -workspace "$WORKSPACE" -scheme "$SCHEME" \
  -destination "$DESTINATION" -only-testing:"$TEST_ID" \
  -test-iterations "$ITERATIONS" -run-tests-until-failure
```

Check that the intended case actually ran and inspect the first failure.
With scope to investigate process state, compare normal repetitions
with `-test-repetition-relaunch-enabled YES`. A failure only in the suite
suggests shared fixtures, ordering or parallel access. For async races
check [completion and cleanup](../swift-testing/SKILL.md).

After a targeted fix, repeat the same experiment. Report the exact
command, observed iterations and failures before and after, and what
remains uncertain. A passing retry alone cannot verify a fix.
