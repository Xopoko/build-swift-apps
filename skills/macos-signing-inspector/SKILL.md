---
name: macos-signing-inspector
description: Diagnose signatures, entitlements, sandbox and Gatekeeper failures on an existing Mac app or executable.
---

# macOS signing and Gatekeeper

Work on the exported artifact on the affected Mac. Preserve its signature,
entitlements and quarantine metadata. Record the OS, distribution channel
and failure as experienced by the user.

1. Inspect the signer, flags, timestamp and entitlements with
   `codesign -dvvv --entitlements - "$APP"`. Verify the signature with
   `codesign --verify --strict --verbose=2 "$APP"`. Check a named helper,
   extension or framework separately. Compare the signed entitlements
   with the required capability and the owning target's configuration.
2. For an app bundle on macOS 14+, run
   `syspolicy_check distribution "$APP"`. On older systems use
   `spctl -a -t execute -vv "$APP"` as a limited assessment. For a signed
   installer use `spctl -a -t install -vv "$PKG"`. A bare command-line
   executable needs its own signature checks and a launch in the intended
   context. A valid signature alone cannot establish first-launch behavior.
3. Reproduce distribution failures with a fresh download on a clean test
   Mac when available. For a developer signing failure, check the build
   Mac's local identities with `security find-identity -p codesigning -v`.

If project access is in scope, compare the affected component with
[`GetTargetBuildSettings`](../../shared/xcode-mcp.md#files-and-settings),
including `CODE_SIGN_ENTITLEMENTS` and hardened runtime. Base conclusions
about the shipped binary on its actual signature.

Report the failing component, evidence and smallest relevant repair. For
loader failures see [binary tools](references/binary-tools.md). For export
checks see [Developer ID packaging](../macos-notarization-packager/SKILL.md)
and [Apple's distribution guidance](https://developer.apple.com/forums/thread/706442).
