---
name: appstore-signing-setup
description: "Configure App Store signing assets, bundle IDs, capabilities, distribution certificates and provisioning profiles including Ad Hoc devices."
---

# App Store Signing Setup

Follow [ASC operations](../../shared/asc/operations.md). Inventory the team,
targets, capabilities, keychain identities and existing profiles first. Reuse
valid assets. Creation, revocation and encrypted sync are independent writes.
Store keys, CSRs and downloaded profiles in a private directory outside git.

For project-side checks, match each [Xcode target](../../shared/xcode-mcp.md#files-and-settings)
to the team, bundle ID and entitlements file. An `AddEntitlement` project
edit does not establish portal capability or profile coverage. Recheck
the signed product separately.

## Preconditions

Auth is configured (`asc auth login` or `ASC_*` env vars), bundle id/platform are known, and certificate creation has a CSR or will use `--generate-csr`.

## Workflow

1. Bundle ID:
   - `asc bundle-ids list --paginate`
   - `asc bundle-ids create --identifier "com.example.app" --name "Example" --platform IOS`
2. Capabilities:
   - `asc bundle-ids capabilities list --bundle "BUNDLE_ID"`
   - `asc bundle-ids capabilities add --bundle "BUNDLE_ID" --capability ICLOUD`
   - use `--settings '[{"key":"ICLOUD_VERSION","options":[{"key":"XCODE_13","enabled":true}]}]'` when required
3. Certificate:
   - `asc certificates list --paginate`
   - `asc certificates create --certificate-type DISTRIBUTION --csr "$PRIVATE_SIGNING_DIR/cert.csr"`
   - `asc certificates create --certificate-type DISTRIBUTION --generate-csr --key-out "$PRIVATE_SIGNING_DIR/dist.key" --csr-out "$PRIVATE_SIGNING_DIR/dist.csr"`
4. Profile:
   - `asc profiles create --name "AppStore Profile" --profile-type IOS_APP_STORE --bundle "BUNDLE_ID" --certificate "CERT_ID"`
   - development/ad-hoc also pass `--device "DEVICE_ID"`
5. Download, inspect, install:
   - `asc profiles download --id "PROFILE_ID" --output "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision"`
   - `asc profiles inspect --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision" --output table`
   - `asc profiles inspect --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision" --entitlements --output markdown`
   - `asc profiles local install --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision"`
   - `asc profiles local list --output table`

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

## Ad Hoc device coverage

Read `asc devices list --paginate` for the selected team. Match the private
UDID list against enabled devices. Check a valid distribution identity and
an iOS Ad Hoc profile per signed target. Inspect the exported embedded
profiles privately with `security cms -D -i "$PROFILE"` and confirm expiry,
team, app ID, certificate, entitlements and every requested device in
`ProvisionedDevices`. Flag unintended recipients. Registration and profile
changes affect the Apple account. Only perform requested changes and verify
again after [export](../appstore-archive-uploader/SKILL.md#ad-hoc-distribution).
Report counts and gaps without identifiers.

## Notes

Check `--help` for enum values. Use `--paginate` for large accounts. `--certificate` accepts comma-separated IDs. Device management uses `asc devices` with UDID. Local profile commands operate on disk, not ASC API resources.
