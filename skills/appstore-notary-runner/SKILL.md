---
name: appstore-notary-runner
description: "Run Apple notarization for a signed macOS Developer ID artifact, inspect rejection logs or staple tickets."
---

# App Store Notary Runner

Use `xcrun notarytool` with an existing Keychain profile for Developer ID
distribution outside the Mac App Store. For an existing submission use
`xcrun notarytool info "$ID" --keychain-profile "$PROFILE"` and, for a
completed submission, `xcrun notarytool log "$ID" --keychain-profile "$PROFILE"`.
For an explicit asc workflow use `asc notarization status --id "$ID"` or
`asc notarization log --id "$ID"`. Stop after the requested read.
Keep credentials local. A status check needs no new build or upload.

Use `macos-notarization-packager` first when the artifact is not clearly distribution-ready. Use `macos-signing-inspector` for local code-signing, entitlement, Gatekeeper, or trust-policy diagnosis.

## Preparing a new artifact on macOS

- Use Xcode and signed artifacts on the Mac that owns the project.
- Check `xcrun notarytool help submit` and confirm the intended team.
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
