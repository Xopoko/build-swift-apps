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

For local inspection use the available product and profiles. For portal
changes verify the account and platform. For certificate creation choose
an existing CSR or `--generate-csr`. Set `PRIVATE_SIGNING_DIR` to a private
working directory before any file operation. Use only the requested steps.

## Workflow

1. Bundle ID:
   - `asc bundle-ids list --identifier "com.example.app" --paginate`
   - Match the exact identifier. Extensions can also appear. Use the
     matching resource ID for `--bundle` below.
   - `asc bundle-ids create --identifier "com.example.app" --name "Example" --platform IOS`
2. Capabilities:
   - `asc bundle-ids capabilities list --bundle "BUNDLE_ID"`
   - `asc bundle-ids capabilities add --bundle "BUNDLE_ID" --capability ICLOUD`
   - Check allowed setting and option keys for the actual capability.
     The CLI can pass unknown values through `--settings`. Read back
     the result before generating a profile.
3. Certificate:
   - `asc certificates list --paginate`
   - `asc certificates create --certificate-type DISTRIBUTION --csr "${PRIVATE_SIGNING_DIR:?}/cert.csr"`
   - `asc certificates create --certificate-type DISTRIBUTION --generate-csr --key-out "${PRIVATE_SIGNING_DIR:?}/dist.key" --csr-out "${PRIVATE_SIGNING_DIR:?}/dist.csr"`
4. Profile:
   - `asc profiles create --name "AppStore Profile" --profile-type IOS_APP_STORE --bundle "BUNDLE_ID" --certificate "CERT_ID"`
   - For development or Ad Hoc, match each UDID to its enabled device
     resource and pass its ID with `--device "DEVICE_ID"`.
5. Download, inspect, install:
   - `asc profiles download --id "PROFILE_ID" --output "${PRIVATE_SIGNING_DIR:?}/AppStore.mobileprovision"`
   - `asc profiles inspect --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision" --output table`
   - `asc profiles inspect --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision" --entitlements --output markdown`
   - `asc profiles local install --path "$PRIVATE_SIGNING_DIR/AppStore.mobileprovision"`
   - `asc profiles local list --output table`

See [rotation and encrypted sync](references/rotation-and-sync.md) only for
requested certificate replacement, cleanup or transfer of signing material.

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

Check `--help` for enum values. `--certificate` accepts comma-separated IDs.
Local profile commands operate on disk.
