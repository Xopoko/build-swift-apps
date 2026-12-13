# Build, Upload, And Submit

Use this reference for the concrete local build and upload flow.

## Variables

Inspect the installed `xcodebuild -help` and `xcrun altool --help` for current
syntax. Use only the stages authorized for this release. Prefer a fresh private
directory for each run. Resolve the actual app product and exported IPA
names from the archive and export output. A scheme can have a different name.

```bash
project_path="$PWD/MyApp.xcodeproj"
workspace_path="$PWD/MyApp.xcworkspace"
scheme="MyApp"
configuration="Release"
team_id="ABCDE12345"
bundle_id="com.example.myapp"
profile_name="MyApp App Store"
release_dir="$(mktemp -d)" || exit 1
product="MyApp"
ipa_name="MyApp.ipa"
api_key="$ASC_KEY_ID"
api_issuer="$ASC_ISSUER_ID"
api_key_path="$ASC_PRIVATE_KEY_PATH"
```

Set `skill_dir` to the installed `appstore-release-director` directory. Choose exactly one of `-project "$project_path"` and `-workspace "$workspace_path"`.

## Bump Build Number

Find the source of truth before editing. Examples:

- Tuist: `Project.swift`
- Xcode project: the owning xcconfig, `project.xcproj` or `project.pbxproj`
- Generated Info.plist: only edit if it is the true source
- Expo: `app.json`, `app.config.*`, or native project after prebuild
- Flutter: `pubspec.yaml`
- Fastlane: `fastlane/Appfile`, `Fastfile`, or lane variables

For a new upload check the proposed build number against [current builds](../../appstore-build-monitor/SKILL.md).
An audit or re-export alone does not require a version change.

## Regenerate Project If Needed

Examples:

```bash
tuist generate --no-open
npx expo prebuild --platform ios
pod install
```

Use the repository's documented commands. Do not run a generator blindly if the repo does not use one.

## Test

Run the project's release-relevant tests:

```bash
# Select an available, supported destination and set UDID to its identifier.
xcodebuild -project "$project_path" -scheme "$scheme" -showdestinations
xcodebuild test \
  -project "$project_path" \
  -scheme "$scheme" \
  -destination "platform=iOS Simulator,id=$UDID"
```

If tests are not available or a simulator is unavailable, record that explicitly in the final report.

## Archive

Use the project signing settings per target. The following manual overrides
are for a single signed app target only. Do not assign the main profile to
extensions. For automatic signing omit these overrides.

```bash
set -o pipefail
mkdir -p "$release_dir"

xcodebuild archive \
  -project "$project_path" \
  -scheme "$scheme" \
  -configuration "$configuration" \
  -destination 'generic/platform=iOS' \
  -archivePath "$release_dir/$scheme.xcarchive" \
  CODE_SIGN_STYLE=Manual \
  DEVELOPMENT_TEAM="$team_id" \
  CODE_SIGN_IDENTITY='Apple Distribution' \
  PROVISIONING_PROFILE_SPECIFIER="$profile_name" \
  | tee "$release_dir/archive.log"
```

For a workspace, replace `-project "$project_path"` with `-workspace "$workspace_path"`.

## Generate ExportOptions.plist

For manual App Store signing run the helper below with a new output path.
It defaults to Apple Distribution and preserves the verified build number.
Add `--additional-profile "com.example.myapp.widget=Widget Profile"` for
each additional target requiring a profile. For automatic signing use the
project's export options.

```bash
python3 "$skill_dir/scripts/make_export_options.py" \
  --bundle-id "$bundle_id" \
  --profile-name "$profile_name" \
  --team-id "$team_id" \
  --output "$release_dir/ExportOptions.plist"
```

Inspect it:

```bash
plutil -p "$release_dir/ExportOptions.plist"
```

## Export IPA

```bash
set -o pipefail
export_dir="$release_dir/export"

xcodebuild -exportArchive \
  -archivePath "$release_dir/$scheme.xcarchive" \
  -exportPath "$export_dir" \
  -exportOptionsPlist "$release_dir/ExportOptions.plist" \
  | tee "$release_dir/export.log"
```

Use a fresh export directory for each run. Find the IPA and record its checksum:

```bash
find "$export_dir" -maxdepth 1 -name '*.ipa' -print
shasum -a 256 "$export_dir/$ipa_name" > "$release_dir/ipa.sha256"
```

## Preflight

Run the helper against the archived app Info.plist and exported IPA. It checks
the bundle ID, version, build and encryption declaration against the archive
and reports the SHA-256. Add `--require-encryption-false` only when the owner
has established that this is the correct declaration. Use only trusted,
public URLs with no tokens. Each URL triggers a network GET. Omit those
arguments for offline checks. Run Apple validation separately.

```bash
python3 "$skill_dir/scripts/appstore_preflight.py" \
  --app-plist "$release_dir/$scheme.xcarchive/Products/Applications/$product.app/Info.plist" \
  --expected-bundle-id "$bundle_id" \
  --expected-version "1.0" \
  --expected-build "42" \
  --ipa "$export_dir/$ipa_name" \
  --legal-url "https://example.com/privacy" \
  --legal-url "https://example.com/terms"
```

Add project-specific checks for runtime configuration. For example, inspect a runtime plist in the archive and fail if it points to localhost or staging.

## Validate IPA

Apple validation sends the artifact to Apple. Perform it only when in
scope. These `altool` examples use a team API key and a compatible Xcode.
Choose one upload path per build, including any [asc alternative](../../appstore-archive-uploader/SKILL.md).

```bash
set -o pipefail
xcrun altool --validate-app "$export_dir/$ipa_name" \
  --api-key "$api_key" \
  --api-issuer "$api_issuer" \
  --p8-file-path "$api_key_path" \
  2>&1 | tee "$release_dir/altool-validate.log"
```

## Upload IPA

Only upload when authorized. Check ASC first if an earlier attempt may have succeeded.

```bash
set -o pipefail
xcrun altool --upload-app -f "$export_dir/$ipa_name" \
  --api-key "$api_key" \
  --api-issuer "$api_issuer" \
  --p8-file-path "$api_key_path" \
  2>&1 | tee "$release_dir/altool-upload.log"
```

Extract and record the delivery UUID from the upload output.

## Poll Build Processing

```bash
xcrun altool --build-status \
  --delivery-id "$delivery_uuid" \
  --api-key "$api_key" \
  --api-issuer "$api_issuer" \
  --p8-file-path "$api_key_path" \
  --output-format json \
  | tee "$release_dir/altool-build-status.json"
```

Match the delivery to the [processed build](../../appstore-build-monitor/SKILL.md).
Require an explicit VALID state and check App Store eligibility before
linking it to a version. On timeout, report the last known state.

## Link And Submit

Stop at the requested endpoint. For authorized changes, use App Store Connect API tooling or the project release script.

1. Find the App Store version resource.
2. Find the processed build resource.
3. Update the App Store version build relationship.
4. Verify the relationship.
5. Create or update review submission.
6. Add the App Store version item.
7. Submit for review.
8. Verify final state.

A metadata-only correction may reuse the valid binary. For binary changes, repeat the relevant validation steps and upload or attach a new build only when authorized.
