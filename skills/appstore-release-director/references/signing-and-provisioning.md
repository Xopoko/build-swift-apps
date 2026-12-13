# Signing And Provisioning

Use this reference when creating or verifying Apple signing assets.

## Scope

Check access for the requested stage. Apple allows the Developer role to
[upload builds](https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds/).
Verify signing and review permissions separately. Local inspection of an
existing archive requires neither API credentials nor a private key.

For new builds match the team, capabilities, bundle ID and provisioning
profile of each signed target. Use the project's automatic signing setup
when configured. For local manual signing, verify the distribution identity
and matching private key on the signing host.

## Local Inspection

Use a private working directory outside git. For local signing inspect identities and public certificates.

```bash
security find-identity -p codesigning -v
security find-certificate -a -c 'Apple Distribution' -p > "${release_dir:?}/distribution-certs.pem"
```

Before archiving, set `profile` to the actual installed provisioning profile
for the selected target and `release_dir` to a private working directory.

```bash
security cms -D -i "${profile:?Choose an installed profile}" > "${release_dir:?}/profile.plist" &&
plutil -p "$release_dir/profile.plist"
```

Check the important profile fields:

- `UUID`
- `Name`
- `TeamIdentifier`
- `ApplicationIdentifierPrefix`
- `Entitlements.application-identifier`
- `Entitlements.beta-reports-active`
- enabled capabilities such as App Groups, Push, Associated Domains, Keychain Groups
- `ExpirationDate`
- `DeveloperCertificates`

After a successful [archive](build-upload-submit.md), use the actual product
name to inspect what was embedded. Repeat for each extension and verify the
exported app separately if export re-signs the archive.

```bash
archive_path="$release_dir/$scheme.xcarchive"
embedded="$archive_path/Products/Applications/$product.app/embedded.mobileprovision"
security cms -D -i "$embedded" > "$release_dir/embedded.plist" &&
  plutil -p "$release_dir/embedded.plist"
```

Compare the signed app's `application-identifier` with the profile's allowed
App ID. The [App ID prefix](https://developer.apple.com/library/archive/qa/qa1879/)
can differ from the Team ID. Check each extension separately. Entitlements in
the archive must be compatible with its profile.

## Secret handling

Keep API keys, certificate exports, profiles and decoded plists outside the
repository. Use protected files or the CI secret store. Report identifiers,
fingerprints and expiry only as needed. Keep raw keychain and profile data
private. Use [signing setup](../../appstore-signing-setup/SKILL.md) for
authorized changes to capabilities, certificates and profiles. Check
[upload authentication](build-upload-submit.md#validate-ipa) only when
calling the corresponding tool.

## CI Notes

For CI, prefer a secret-backed setup:

- API key stored as a masked secret file or secure variable.
- `.p12` certificate stored encrypted with a passphrase secret.
- Provisioning profile stored as a secure file.
- Temporary keychain created during CI and deleted after the job.

Never print private key contents or certificate passphrases into logs.
