# Resolve App Store Connect IDs

Use the configured team and the narrowest applicable read. Check the
installed flags. Replace sample IDs, platform, version and build number.
Use `ASC_READ_ONLY=1` when supported.

```bash
asc apps list --bundle-id "com.example.app" --output json
asc apps list --name "My App" --paginate --output json
asc apps info list --app "APP_ID" --output json
asc versions list --app "APP_ID" --platform IOS --paginate --output json
asc builds info --app "APP_ID" --version "1.2.3" --build-number "42" --platform IOS --output json
asc testflight pre-release list --app "APP_ID" --platform IOS --paginate --output json
asc testflight groups list --app "APP_ID" --paginate --output json
asc testflight testers list --app "APP_ID" --email "tester@example.com" --output json
asc review submissions-list --app "APP_ID" --platform IOS --paginate --output json
```

- Verify the parent app, platform and state before choosing an ID. A bundle
  ID, an app ID and an app-info ID belong to different resources.
- Match the marketing version and build number together. The App Store
  version ID, TestFlight pre-release ID and build ID are distinct. Use
  `--latest` only for discovery. A recent upload may still be invisible.
- Check every relevant page before reporting a missing or unique match.
  Return the mapping, filters and unresolved candidates without tester
  details. Leave ambiguous IDs unset and stop dependent writes.
