---
name: appstore-in-app-events
description: "Plan, localize, verify or submit an App Store In-App Event with its schedule, deep link, card and detail media."
---

# App Store In-App Events

Follow [ASC operations](../../shared/asc/operations.md). Separate an offline
brief, draft creation, media changes and review submission. For a planning
request deliver the proposed schedule, locale copy and missing assets only.

## Match the event

Check [Apple's current event requirements](https://developer.apple.com/app-store/in-app-events/)
for eligibility, supported platforms, timing, media and limits. Pin app,
platform, event type, purpose, priority, territories and primary locale.
Convert each local date including daylight-saving changes to an explicit
timestamp. Check [territory schedules](https://developer.apple.com/help/app-store-connect/offer-in-app-events/offer-in-app-events)
for a duration of 15 minutes to 31 days, promotion up to 14 days early
and a maximum 48-hour spread across regional starts. Review overlaps
and availability in each territory.

```bash
asc app-events list --app "$APP_ID" --paginate
asc app-events view --event-id "$EVENT_ID"
asc app-events localizations list --event-id "$EVENT_ID" --paginate
```

Match by ID and schedule. Reuse an editable draft after inspecting its state.
For a new authorized event supply the reviewed values and retain its ID.

```bash
asc app-events create --app "$APP_ID" --name "$REFERENCE" --event-type "$TYPE" \
  --primary-locale "$PRIMARY" --territories "$TERRITORIES" --deep-link "$LINK" \
  --publish-start "$PUBLISH" --start "$START" --end "$END"
```

## Localize and verify

Check the installed command's field limits. Keep the internal reference name
separate from customer copy. For a missing localization use the selected
event ID. For an existing one check `localizations update --help` instead.

```bash
asc app-events localizations create --event-id "$EVENT_ID" --locale "$LOCALE" \
  --name "$NAME" --short-description "$SHORT" --long-description "$LONG"
asc app-events screenshots create --localization-id "$LOC_ID" --path "$CARD" --asset-type EVENT_CARD
asc app-events video-clips create --localization-id "$LOC_ID" --path "$CLIP" --asset-type EVENT_DETAILS_PAGE
```

These are independent media examples. Check both placements, each locale
and processing state via `asc app-events screenshots list` or `video-clips list`.
Resolve delivery errors before retrying. Never replace an unrelated asset.

Open the reviewed link on the matching installed build with
`xcrun simctl openurl "$UDID" "$LINK"` when appropriate. Use
[Apple device input](../../shared/xcode-runtime.md#device-input) to check
the actual destination from cold and warm starts where authorized, including
the signed-out path. A browser fallback or home screen needs investigation.
Confirm universal links on a representative device if Simulator evidence is insufficient.

## Review

Read back schedule, localizations, link and delivered assets. Inspect open
[review submissions and items](../appstore-review-readiness/references/appstore-review-readiness.md#review-items-and-submission).
Ensure every item in the target submission is authorized. For a separate new
submission check `asc app-events submit --help` before using
`asc app-events submit --app "$APP_ID" --event-id "$EVENT_ID" --platform "$PLATFORM" --confirm`.
For an existing draft reconcile the `appEvents` relationship first. After
any interruption query submissions and items again before retrying. Report
event and submission IDs, observed states, schedule and unresolved checks.
