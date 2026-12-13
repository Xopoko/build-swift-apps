# App Review walkthrough

Choose checks by actual features. Use isolated test data and
[Apple device input](../../../shared/xcode-runtime.md#device-input)
for interactive evidence. Use the project's UI tests for regressions.
Preserve existing sessions. Use a disposable destination for fresh-install
and permission tests. Stop before destructive actions, purchases, external
messages or real data transfers unless authorized.

- **First launch and accounts.** Verify onboarding, permission denial,
  login options, recovery and reviewer access to advertised features.
  Check demo credentials through an approved private channel. For account
  creation locate the in-app deletion path and distinguish deactivation.
  Record whether only the confirmation screen or actual completion was tested.
- **Purchases.** Compare live product IDs, prices, trial, renewal and terms
  with the localized paywall. Exercise [restore](../../storekit-purchases/references/testing.md) and cancellation guidance
  with sandbox fixtures. Check current payment rules by storefront, product
  and entitlement before judging external links.
- **AI and sensitive data.** Map each upload to its recipient. Check clear
  disclosure and explicit permission before sharing personal data with
  third-party AI. Verify refusal and cancellation with synthetic data.
  Confirm transfer timing and retention separately with approved network
  or backend evidence. A consent screen alone cannot prove either.
- **Social and user content.** Verify filtering, reporting, blocking and
  support paths without sending real reports. Check age rating and access
  controls for the content available.
- **Kids, health and VPN.** Select the applicable Apple sections for child
  privacy, parental gates, health claims, restricted data uses, network
  extensions and provider eligibility. Escalate unresolved legal facts to
  the owner. Skip unrelated categories.
- **Completeness.** Open support and privacy links. Follow advertised deep
  links. Verify unique working functionality and compare real UI with
  screenshots. Explain similarities or template risks with evidence.
  Source matches cannot establish a spam rejection.

## Accessibility

Map [Accessibility Nutrition Labels](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels/)
to the app's common tasks on each claimed device family. With authorized
ASC access read `asc accessibility list --app "$APP_ID" --paginate` and
distinguish published claims from drafts. Use the
[XCTest audit](../../xcode-ui-test-stabilizer/SKILL.md#accessibility-audits)
on each relevant screen. Also exercise VoiceOver focus, order and custom
actions, large Dynamic Type, Reduce Motion, contrast and touch targets.
Verify assistive technology on supported hardware when needed. Record
task, settings, result and untested paths by family. Keep untested claims
open and leave publishing declarations to a separate authorized operation.
