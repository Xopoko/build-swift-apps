---
name: appstore-archive-uploader
description: "Build, export or upload an IPA or macOS PKG to App Store Connect. Handle iOS Ad Hoc distribution and build numbering."
---

# App Store Archive Uploader

Before invoking Apple-only binaries, confirm the execution context is macOS. From Windows or Linux, run those steps in a Mac SSH project or through an already configured remote transport; do not retry missing Apple binaries locally.

Use the repository's release command or Xcode's archive and export actions.
Local builds do not need an App Store Connect CLI profile.
Follow [ASC operations](../../shared/asc/operations.md). Choose just the
requested steps. Use fresh output paths. For local export inspect
`ExportOptions.plist` and ensure the destination is `export`. Upload, beta
distribution and App Review submission each require their own scope.

## Preconditions

Use full Xcode and working signing for archives. Verify the selected
credential source before remote operations. Uploading an existing,
validated artifact does not require rebuilding it.

## Version And Build

Use [Xcode MCP](../../shared/xcode-mcp.md#files-and-settings) to locate
the owning app and extension targets when helpful. Verify values under
the archive configuration. `BuildProject` cannot create a release archive.

Check `MARKETING_VERSION` and `CURRENT_PROJECT_VERSION` in the effective
settings of each release target. Change the owning xcconfig, generator
manifest or [native project](../xcode-project-editor/SKILL.md) only for a
requested bump. Preserve extension compatibility. For the next available
number check App Store Connect or `asc builds next-build-number` first.

## iOS/tvOS/visionOS

```bash
out="$(mktemp -d)" || exit 1
xcodebuild archive -workspace "App.xcworkspace" -scheme "App" -configuration Release \
  -destination "generic/platform=iOS" -archivePath "$out/App.xcarchive" &&
xcodebuild -exportArchive -archivePath "$out/App.xcarchive" \
  -exportOptionsPlist "ExportOptions.plist" -exportPath "$out/export"
```

Use `-project "App.xcodeproj"` for project-only apps. Adapt the destination to the requested platform. Compare the archive and
exported IPA with [the local preflight](../appstore-release-director/references/build-upload-submit.md#preflight).
For steps that depend on processing, check the exact build ID with
[Build Monitor](../appstore-build-monitor/SKILL.md). Require VALID even if the upload command exited zero.

For an authorized upload use Xcode Organizer or the existing upload workflow.
For an asc-based workflow, set `IPA` to the verified exported file.
The following commands are alternatives.
Choose `publish` only if the additional effects are authorized. Do not upload the same build twice.

```bash
asc builds upload --app "APP_ID" --ipa "$IPA" --wait
asc publish testflight --app "APP_ID" --ipa "$IPA" --group "GROUP_ID" --wait
asc publish appstore --app "APP_ID" --ipa "$IPA" --version "1.2.3" --wait
asc publish appstore --app "APP_ID" --ipa "$IPA" --version "1.2.3" --wait --submit --confirm
```

## Ad Hoc distribution

For registered iOS devices check [profile coverage](../appstore-signing-setup/SKILL.md#ad-hoc-device-coverage)
first. Use the local export above with the method supported by
`xcodebuild -help` (current Xcode uses `release-testing`). Inspect the
exported profiles and identity. When available use `asc distribute inspect --ipa "$IPA"`
as an additional local check. Stop here for a local IPA request.

For a requested private delivery via an existing S3-compatible destination,
use an owner-only directory outside git. Review the existing configuration
for the exact devices, signing identity, channel and storage destination.
Keep credentials and signed links out of the config, logs and reports.

```bash
asc distribute plan --archive-path "$ARCHIVE" --config "$CONFIG" --plan "$PLAN" --state-dir "$STATE"
```

Read all account, export and storage effects. For a fully authorized plan
use `asc distribute apply --plan "$PLAN" --confirm "$PLAN_HASH"`
with its exact hash. Replan on drift. After interruption inspect
`asc distribute status --run "$RUN" --state-dir "$STATE"` before considering
`resume` on that same recoverable run. Verify the receipt and remote
objects with `asc distribute verify --run "$RUN" --state-dir "$STATE"`.
Report actual device installation only when independently observed.
Sharing links or sending notifications requires separate scope.

## macOS App Store

```bash
out="$(mktemp -d)" || exit 1
xcodebuild archive -project "MacApp.xcodeproj" -scheme "MacApp" -configuration Release \
  -destination "generic/platform=macOS" -archivePath "$out/MacApp.xcarchive" &&
xcodebuild -exportArchive -archivePath "$out/MacApp.xcarchive" \
  -exportPath "$out/export" -exportOptionsPlist "ExportOptions.plist"
```

For an authorized asc upload only, set `PKG` to the actual verified export.

```bash
asc builds upload --app "APP_ID" --pkg "$PKG" \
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
