# Distribution and store operations

Choose the skill for the requested stage under the plugin's `skills/` directory.
Carry the app, team, platform, version, build and any limits on live actions
between stages. Check remote state before retrying an ambiguous write.

## Release and signing

- Go/no-go assessment or sequence: `appstore-release-planner`.
  Coordinate a whole release: `appstore-release-director`.
  Validate, stage, submit or track review: `appstore-review-readiness`.
- Existing Mac signature, entitlements or Gatekeeper: `macos-signing-inspector`.
  Developer ID package readiness: `macos-notarization-packager`.
  ASC notarization, status, logs or stapling: `appstore-notary-runner`.
  Provisioning profiles and certificates: `appstore-signing-setup`.
- Archive, export or upload: `appstore-archive-uploader`. Build processing:
  `appstore-build-monitor`. Beta groups and testers: `appstore-testflight-coordinator`.
  Crash reports or feedback: `appstore-crash-insights`.

## Storefront

- Edit or sync listing JSON: `appstore-metadata-sync`. Translate a listing:
  `appstore-metadata-localizer`. What's New or promotional copy only:
  `appstore-release-notes-writer`. Search visibility: `appstore-aso-auditor`.
- Capture screenshots: `appstore-screenshot-pipeline`. Design or translate
  marketing panels: `appstore-screenshot-studio`. Check existing files:
  `appstore-screenshot-validator`.
- Localize IAP or subscription names: `appstore-subscription-localizer`.
  Prices or availability: `appstore-pricing-planner`. RevenueCat mappings:
  `appstore-revenuecat-sync`.

## Tools and accounts

- Resolve IDs: `appstore-id-resolver`. New app record: `appstore-record-creator`.
  General asc CLI or API: `appstore-connect-cli`. Named workflows: `appstore-workflow-runner`.
- Apple Ads campaigns and reports: `appstore-ads-operator`.
  Wall of Apps entries: `appstore-wall-publisher`.
