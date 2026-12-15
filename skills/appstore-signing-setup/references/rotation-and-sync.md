# Signing asset maintenance

## Rotation

Before revoking or deleting, verify that all dependent apps and CI jobs can
sign with the replacement. Require approval for each affected ID. The
following commands are alternatives. Verify the resulting state.

- `asc certificates revoke --id "CERT_ID" --confirm`
- `asc profiles delete --id "PROFILE_ID" --confirm`
- `asc profiles local clean --expired --dry-run`
- `asc profiles local clean --expired --confirm`

## Encrypted Sync

Inspect `asc signing sync push --help` and the
[signing sync guide](https://github.com/rorkai/App-Store-Connect-CLI/blob/main/website/src/content/docs/commands/signing.mdx).
Confirm the private destination and exact identity before sending signing
material. Use protected files or secret injection. Never put passwords on
the command line. Choose one direction.

```bash
asc signing sync push \
  --bundle-id "com.example.app" \
  --profile-type IOS_APP_STORE \
  --repo "git@github.com:team/certs.git" \
  --password-file "$SYNC_PASSWORD_FILE" \
  --identity "$DISTRIBUTION_P12" \
  --identity-password-file "$P12_PASSWORD_FILE"

asc signing sync pull \
  --repo "git@github.com:team/certs.git" \
  --password-file "$SYNC_PASSWORD_FILE" \
  --output-dir "$PRIVATE_SIGNING_DIR"
```

For CI check support for `ASC_SIGNING_SYNC_PASSWORD`. Treat keychain import and profile installation as separate operations. Verify each target and report the certificate fingerprint, profile expiry and any unresolved entitlement mismatch.
