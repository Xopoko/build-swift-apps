---
name: appstore-record-creator
description: "Create an App Store Connect New App record in a visible browser for a registered bundle ID."
---

# App Store App Records

Use the [New App form](https://developer.apple.com/help/app-store-connect/create-an-app-record/add-a-new-app/)
in a visible, signed-in App Store Connect session. Leave login and 2FA to
the user. Never export cookies.

1. Confirm the team, role (Account Holder, Admin or App Manager), latest
   agreement and a registered, unused bundle ID.
   Check Apps or use `asc apps list --bundle-id "com.example.app" --output json`.
   Inspect registration with `asc bundle-ids list --paginate` if needed.
   For a missing registration use `appstore-signing-setup` only if creation
   is authorized. For a universal purchase use one record for all platforms.
   Watch-only apps use the iOS platform in App Store Connect.
2. Verify the app name (2-30 characters), SKU (immutable after creation),
   platform(s), primary language, access level and
   users for limited access. Preserve the intended developer name. Resolve
   ambiguous fields before creating the record.
3. Open [Apps](https://appstoreconnect.apple.com/apps), use the add menu,
   choose New App and fill the verified fields. Use visible labels and wait
   for the exact bundle ID. Recheck validation errors and the selected team.
4. Click Create once if the user requested creation for these details. If
   the result is unclear, recheck Apps by bundle ID before any retry.
5. Verify the new app ID, bundle ID and platforms in Apps or via
   `asc apps view --id "APP_ID" --output json`. Report unresolved setup
   separately. Categories, pricing and availability require their own scope.

For a project using `asc web apps create`, inspect its installed help before
reusing it. It can register a missing bundle ID, change a conflicting name
by default and apply access after creation. Check `--auto-rename=false`
for an exact name and verify both the record and access on partial failure.
