# Verify a UI change

Turn the report into a starting state, an action and an expected result.
For a regression, reproduce it before editing when possible. Preserve
unrelated styling and behavior.

With Xcode MCP, use a [rendered preview](../xcode-runtime.md#preview)
for static appearance. Check interactions on the [running Mac app](../xcode-runtime.md#launch-and-debugger)
or [selected device](../xcode-runtime.md#device-input). For live Simulator
input delegate the specific reproduction to Apple's `device-interaction`
skill when available. Choose an installed-app session for existing state
and a workspace session to verify a changed build.

After a change, confirm the new build is running on the intended target.
[Verify the product](../verify-product.md) by installed bundle and process.
Before capturing each state, check the foreground scene and wait for
the selected record's content or another sign of the expected state.
A launch result, fixed delay or first frame can still leave the app on
a loading screen. Set a timeout and report the state reached if it expires.

For before and after images, match the device, viewport, scale, data,
scroll position, keyboard, locale, appearance and text size where relevant.
For motion, align frames by the same event or animation phase. Flag any
mismatch that could explain the difference.

| Claim | Evidence |
| --- | --- |
| Layout or appearance | Inspect the rendered screen at the reported size for spacing, clipping or contrast. |
| Interaction | Use the reported input on the actual control. Verify a change from the starting state in the intended record or window. A visible label can still sit behind an overlay. |
| Transition | Observe the motion live or inspect a recording. A final frame only shows where it ended. |
| Persistence | Reopen the affected view or relaunch as required and check the saved value without reseeding it. |

Over SSH, check which display, capture and input tools can reach the target
session. Use a focused UI test when it can exercise the same path. If access
is limited, report exactly what the build, logs or captures establish and
which interaction remains unverified. Keep captures private and out of Git.
