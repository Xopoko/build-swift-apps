# Distribution and store operations

Choose the skill for the requested stage under the plugin's `skills/` directory.
Carry the app, team, platform, version, build and any limits on live actions
between stages. Check remote state before retrying an ambiguous write.

## Release and signing

- Decide whether a build is ready to submit or ship: `appstore-release-planner`.
  Coordinate a whole release: `appstore-release-director`.
  Run ASC validation, stage, submit, track review or answer a rejection: `appstore-review-readiness`.
- App Review risks, privacy manifests, required reasons, in-app consent
  and accessibility declarations: `appstore-compliance-auditor`.
- Read-only review of Xcode security settings: `xcode-project-auditor`.
- Existing Mac signature, entitlements or Gatekeeper: `macos-signing-inspector`.
  Developer ID package readiness: `macos-notarization-packager`.
  Apple notarization, status, logs or stapling: `appstore-notary-runner`.
  Provisioning profiles, Ad Hoc device coverage and certificates: `appstore-signing-setup`.
- Archive, export, Ad Hoc distribution or upload: `appstore-archive-uploader`. Build processing:
  `appstore-build-monitor`. Beta groups and testers: `appstore-testflight-coordinator`.
  Xcode field performance, crash signatures or TestFlight feedback: `appstore-crash-insights`.

## Storefront

- App Store Connect Analytics reports, acquisition conversion or engagement:
  `appstore-analytics-reports`. Store event schedules, cards, media, deep
  links and event submissions: `appstore-in-app-events`.

- Edit or sync listing JSON: `appstore-metadata-sync`. Translate a listing:
  `appstore-metadata-localizer`. What's New or promotional copy only:
  `appstore-release-notes-writer`. Search visibility: `appstore-aso-auditor`.
- Capture screenshots: `appstore-screenshot-pipeline`. Design or translate
  marketing panels: `appstore-screenshot-studio`. Check existing files:
  `appstore-screenshot-validator`.
- App-side purchasing, transaction delivery or restore: `storekit-purchases`.
  For catalog mappings keep the store workflows below.
- Localize IAP or subscription names: `appstore-subscription-localizer`.
  Prices or availability: `appstore-pricing-planner`. RevenueCat mappings:
  `appstore-revenuecat-sync`.

## Tools and accounts

- Resolve IDs, configure asc or inspect the API with `appstore-connect-cli`.
  New app record: `appstore-record-creator`. Named workflows: `appstore-workflow-runner`.
- Apple Ads campaigns and reports: `appstore-ads-operator`.
