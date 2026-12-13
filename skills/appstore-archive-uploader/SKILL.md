---
name: appstore-archive-uploader
description: "Build, export or upload an IPA or macOS PKG to App Store Connect. Includes version and build numbering."
---

# App Store Archive Uploader

Before invoking Apple-only binaries, confirm the execution context is macOS. From Windows or Linux, run those steps in a Mac SSH project or through an already configured remote transport; do not retry missing Apple binaries locally.

Prefer the repository's verified release command or `asc xcode archive/export`.
Follow [ASC operations](../../shared/asc/operations.md). Choose just the
requested steps. Use fresh output paths. For local export inspect
`ExportOptions.plist` and ensure the destination is `export`. Upload, beta
distribution and App Review submission each require their own scope.

## Preconditions

Archives need full Xcode and working signing. Check ASC credentials for remote lookup or upload. An existing upload-ready file does not require a new archive.

## Version And Build

Identify the source of truth first. Use the owning manifest for generated
projects. Choose one edit or bump after resolving the intended number.

```bash
asc xcode version view
asc xcode version edit --version "1.3.0" --build-number "42"
asc xcode version bump --type build
asc xcode version bump --type patch
asc builds next-build-number --app "APP_ID" --version "1.2.3" --platform IOS --output json
asc xcode version edit --build-number "NEXT_BUILD"
```

Use `--project-dir`, `--project`, and `--target` for multi-project/target determinism.

## iOS/tvOS/visionOS

```bash
asc xcode archive --workspace "App.xcworkspace" --scheme "App" --configuration Release \
  --clean --archive-path ".asc/artifacts/App.xcarchive" \
  --xcodebuild-flag=-destination --xcodebuild-flag=generic/platform=iOS --output json

asc xcode export --archive-path ".asc/artifacts/App.xcarchive" \
  --export-options "ExportOptions.plist" --ipa-path ".asc/artifacts/App.ipa" \
  --output json
```

Use `--project "App.xcodeproj"` for project-only apps. Adapt the destination to the requested platform. Compare the archive and
exported IPA with [the local preflight](../appstore-release-director/references/build-upload-submit.md#preflight).
For steps that depend on processing, check the exact build ID with
[Build Monitor](../appstore-build-monitor/SKILL.md). Require VALID even if the upload command exited zero.

For upload only use `asc builds upload`. The following commands are alternatives.
Choose `publish` only if the additional effects are authorized. Do not upload the same build twice.

```bash
asc builds upload --app "APP_ID" --ipa ".asc/artifacts/App.ipa" --wait
asc publish testflight --app "APP_ID" --ipa ".asc/artifacts/App.ipa" --group "GROUP_ID" --wait
asc publish appstore --app "APP_ID" --ipa ".asc/artifacts/App.ipa" --version "1.2.3" --wait
asc publish appstore --app "APP_ID" --ipa ".asc/artifacts/App.ipa" --version "1.2.3" --wait --submit --confirm
```

## macOS App Store

```bash
asc xcode archive --project "MacApp.xcodeproj" --scheme "MacApp" --configuration Release \
  --clean --archive-path ".asc/artifacts/MacApp.xcarchive" \
  --xcodebuild-flag=-destination --xcodebuild-flag=generic/platform=macOS --output json

xcodebuild -exportArchive -archivePath ".asc/artifacts/MacApp.xcarchive" \
  -exportPath ".asc/artifacts/MacAppExport" -exportOptionsPlist "ExportOptions.plist"

asc builds upload --app "APP_ID" --pkg ".asc/artifacts/MacAppExport/MacApp.pkg" \
  --version "1.0.0" --build-number "123" --wait
```

For PKG uploads supply the actual `--version` and `--build-number`. Verify
the returned build ID matches the intended app, version and platform.
Report the artifact path, validation, upload and processing state separately.

## Fallback And Troubleshooting

- Check the project's build path and installed `xcodebuild -help` for platform-specific archive or export options.
- For missing profiles inspect the team and profiles first. `-allowProvisioningUpdates` can modify Apple resources. Use it only with authorization.
- Build number too low: resolve `asc builds next-build-number`, edit, rebuild, upload.
- Missing macOS icon: fix ICNS/asset catalog sizes, rebuild, export/upload.
- Use `--overwrite` only when intentionally replacing local artifacts.
- For submission readiness, use `appstore-review-readiness`.
