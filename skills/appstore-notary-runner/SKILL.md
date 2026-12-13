---
name: appstore-notary-runner
description: "Run asc notarization for a signed macOS Developer ID artifact, inspect rejection logs or staple tickets."
---

# App Store Notary Runner

For a status or log request, use authenticated `asc notarization status --id "SUBMISSION_ID"`
or `asc notarization log --id "SUBMISSION_ID"`. Report the observed status,
responsible binary and diagnostic if available. Stop there. A read by ID
does not require a local build, signing key or new submission.

Use for macOS apps distributed outside the App Store with Developer ID signing and Apple notarization.

Use `macos-notarization-packager` first when the artifact is not clearly distribution-ready. Use `macos-signing-inspector` for local code-signing, entitlement, Gatekeeper, or trust-policy diagnosis.

## Preparing a new artifact on macOS

- Use Xcode and signed artifacts on the Mac that owns the project.
- `asc auth login` or `ASC_*`.
- For signing a new app, confirm a Developer ID Application identity in the keychain.
- For an already signed artifact verify the signature without requiring access to the private key.

## Submit or staple

1. Check the signing identity. If a submission ID already exists for this artifact, inspect its status and log before submitting again.
2. If the artifact is not clearly Developer ID ready, route to `macos-notarization-packager` before exporting or submitting.
3. Verify signing and the timestamp, then package as ZIP, DMG, or PKG. Submit the exact artifact to Apple only when authorized. Preserve its checksum and submission ID.
4. Check status and log by ID. Report pending or rejected with the observed issue. Reconcile timeouts before retrying.
5. After `Accepted`, staple and validate the ticket on the submitted DMG or PKG. For ZIP distribution, staple its app bundle and regenerate the ZIP.

## References

- `references/appstore-notary-runner.md` for detailed preflight, archive, export, submit, status, stapling, DMG, PKG, and troubleshooting commands.
