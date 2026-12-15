---
name: appstore-archive-uploader
description: "Build, export or upload an IPA or macOS PKG to App Store Connect. Handle iOS Ad Hoc distribution and build numbering."
---

# App Store Archive Uploader

Run Xcode steps on macOS. Use a remote Mac only for a requested remote
build through an existing transport.

Use the repository's release command or Xcode's archive and export actions.
Local builds do not need an App Store Connect CLI profile.
Follow [ASC operations](../../shared/asc/operations.md). Choose just the
requested steps. Use fresh output paths. For local export inspect
`ExportOptions.plist` and ensure the destination is `export`. Upload, beta
distribution and App Review submission each require their own scope.

## Preconditions

Use full Xcode and working signing for archives. Before uploading compare
the exported build's SDK, Xcode version and minimum OS with
[Apple's upload requirements](https://developer.apple.com/support/upcoming-requirements/)
for that platform and date. Verify the selected credential source before
remote operations. Reuse an existing validated export when possible.

For an offline check inspect `asc ipa-info --path "$IPA"` or
`asc pkg-info --path "$PKG"` when available. Read warnings and check the
signer separately. A readable archive can still be unsigned. Avoid
`asc builds upload --dry-run` for inspection. It can create a remote
upload reservation.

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
For upload only, use the following command. Do not upload the same build twice.

```bash
asc builds upload --app "APP_ID" --ipa "$IPA" --wait
```

For an authorized combined workflow choose `asc publish testflight` or
`asc publish appstore` instead. The former can add groups and notify
[testers](../appstore-testflight-coordinator/SKILL.md). The latter can
create a version and attach the build even without `--submit`.
[Preview the whole submission](../appstore-review-readiness/references/appstore-review-readiness.md#review-items-and-submission)
including any items already in the draft.

## Ad Hoc distribution

For registered iOS devices check [profile coverage](../appstore-signing-setup/SKILL.md#ad-hoc-device-coverage)
first. Use the local export above with the method supported by
`xcodebuild -help` (current Xcode uses `release-testing`). Inspect the
exported profiles and identity. When available use `asc distribute inspect --ipa "$IPA"`
as an additional local check. Stop here for a local IPA request.

For a requested [private delivery](references/delivery.md#private-delivery),
confirm the device list and storage destination before applying a plan.

## macOS App Store

Use the [macOS archive and PKG workflow](references/delivery.md#macos-app-store).
Verify the app, platform, version and build number in the signed export.

## Fallback And Troubleshooting

- Check the project's build path and installed `xcodebuild -help` for platform-specific archive or export options.
- For missing profiles inspect the team and profiles first. `-allowProvisioningUpdates` can modify Apple resources. Use it only with authorization.
- For a rejected build number, compare `asc builds next-build-number`
  with the exported value and pending uploads before a requested rebuild.
- For a missing macOS icon inspect the packaged resources and the
  [icon source](../app-icon-studio/SKILL.md) before rebuilding.
- For submission readiness, use `appstore-review-readiness`.
