# Distribution options

## Private delivery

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
