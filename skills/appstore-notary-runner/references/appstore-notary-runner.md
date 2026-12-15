# App Store Notary Runner Command Reference

## Preflight

```bash
security find-identity -v -p codesigning | grep "Developer ID Application"
```

If a new signature is required and the identity is missing, verify the team and its signing setup. Certificate creation requires separate authorization.

For trust errors such as `Invalid trust settings` or `errSecInternalComponent`,
inspect the trust settings. Identify the specific certificate and override before
changing trust settings.

```bash
security dump-trust-settings
```

## Archive And Export

Only when a new archive is needed, use fresh paths outside the repository.
Set the app product name from the actual export.

```bash
out="$(mktemp -d)" || exit 1
xcodebuild archive -scheme "YourMacScheme" -configuration Release \
  -archivePath "$out/YourApp.xcarchive" -destination "generic/platform=macOS"
```

Use `method=developer-id` and the target team. Match the signing style and profiles to the archive. Check the installed `xcodebuild -help` for supported options.

```bash
xcodebuild -exportArchive -archivePath "$out/YourApp.xcarchive" \
  -exportPath "$out/YourAppExport" -exportOptionsPlist ExportOptions.plist
```

Verify the code signature and check the reported authority and timestamp after
export:

```bash
app="$out/YourAppExport/YourApp.app"
codesign --verify --deep --strict --verbose=2 "$app"
codesign -dvvv "$app"
```

## Submit The Distribution Artifact

For ZIP distribution:

```bash
artifact="$out/YourAppExport/YourApp.zip"
ditto -c -k --keepParent "$app" "$artifact"
```

For DMG distribution, stage the intact bundle in a fresh directory. When
`diskutil image create from --help` is available, use the following path.

```bash
artifact="$out/YourApp.dmg"
stage="$(mktemp -d)" || exit 1
ditto "$app" "$stage/YourApp.app" &&
  diskutil image create from --format UDZO --volumeName "YourApp" "$stage" "$artifact"
```

On older systems replace the last command with
`hdiutil create -volname "YourApp" -srcfolder "$stage" -format UDZO "$artifact"`.
Check that the image contains the app at its root before signing and submitting.

For an unsigned flat installer, use a separate Developer ID Installer certificate:

```bash
artifact="$out/YourApp-signed.pkg"
productsign --sign "Developer ID Installer: YOUR NAME (TEAM_ID)" unsigned.pkg "$artifact"
```

Only for an authorized submission, set `PROFILE` to the existing notarytool
Keychain profile. Preserve the ID, including on timeout. When using an
existing asc workflow choose just one submission path.

```bash
xcrun notarytool submit "$artifact" --keychain-profile "$PROFILE" --wait
```

## Status And Stapling

```bash
xcrun notarytool info "$ID" --keychain-profile "$PROFILE"
xcrun notarytool log "$ID" --keychain-profile "$PROFILE"
```

After the submission reaches `Accepted`, staple and verify the exact DMG or PKG
that was submitted:

```bash
xcrun stapler staple "$artifact"
xcrun stapler validate "$artifact"
```

For ZIP distribution, staple and verify the app, then create a new ZIP containing
that stapled app:

```bash
xcrun stapler staple "$app"
xcrun stapler validate "$app"
ditto -c -k --keepParent "$app" "$out/YourAppExport/YourApp-stapled.zip"
```

## Troubleshooting

- Not Developer ID signed: re-export with `method=developer-id`.
- Missing secure timestamp: use `xcodebuild -exportArchive` or manual `codesign --timestamp`.
- On timeout check submission history and status first. Increase the upload timeout only when a new attempt is warranted.
- Invalid result: fetch the submission log. Common causes are unsigned nested binaries, missing hardened runtime, or embedded libraries without timestamps.

See Apple's [notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow) for accepted archive types and stapling rules.
