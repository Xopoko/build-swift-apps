---
name: macos-notarization-packager
description: Inspect macOS Developer ID archives, nested code, hardened runtime and packaging for notarization readiness.
---

# macOS Developer ID packaging

Identify the distribution channel and actual exported artifact. Use
[signature diagnosis](../macos-signing-inspector/SKILL.md) for a local
trust problem. A project setting alone cannot establish what shipped.

1. Inspect the app's executable, frameworks, helpers, extensions and nested
   apps. Verify each failing component and its entitlements on the Mac.
   Check the signing identity, secure timestamp and hardened runtime for
   the code that needs it. Investigate development-only entitlements.
2. Run `codesign --verify --deep --strict --verbose=2 "$APP"` to verify
   the bundle. If rebuilding, sign nested code before the outer bundle.
   Preserve the app's designated requirements and required capabilities.
   When `syspolicy_check help notary-submission` is available, check the app
   locally with `syspolicy_check notary-submission "$APP"`. Record findings
   separately from [Apple's notarization result](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution/).
3. For an installer, check the separate installer identity and payload.
   See [packaging commands](../macos-signing-inspector/references/binary-tools.md).
   Test the exported copy, including resource lookup and launch.
4. Only for a requested notarization operation, use
   [notary commands](../appstore-notary-runner/SKILL.md). Preserve the
   submission ID and inspect the server log for rejection details.

Report the exact product, checks and first failed prerequisite. Distinguish
local readiness, service acceptance, ticket validation and the result of
a clean-machine launch. Avoid modifying or uploading a bundle during an audit.
