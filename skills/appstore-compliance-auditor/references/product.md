# Evidence in the shipped product

1. Reconcile archive and export identity with the
   [release preflight](../../appstore-release-director/references/build-upload-submit.md#preflight).
   Check extensions and App Clips as separate bundles. For an export difference
   inspect thinning, generated plists, resource copy phases and target membership.
   A changed file alone does not prove a violation.
2. Inventory linked packages, static dependencies, embedded frameworks and
   resource bundles against [Apple's current SDK list](https://developer.apple.com/support/third-party-SDK-requirements/).
   Include repackaged SDKs. Check signature requirements for the actual
   integration. Generate the archive's privacy report in Xcode Organizer.
   Reconcile SDK versions, data purposes, linking and tracking against the
   privacy policy, observed transfers, backend retention and App Privacy answers.
3. Inspect each [privacy manifest](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
   in its owning bundle. Check [structure](https://developer.apple.com/documentation/technotes/tn3181-debugging-invalid-privacy-manifest)
   and [tracking domains](https://developer.apple.com/documentation/technotes/tn3182-adding-privacy-tracking-keys-to-your-privacy-manifest).
   For [required reason APIs](https://developer.apple.com/documentation/technotes/tn3183-adding-required-reason-api-entries-to-your-privacy-manifest)
   trace each call to its purpose and current allowed reason in the correct
   target or SDK. The offline checks cover selected types, presence and
   consistency. An explicit empty required reason API array and tracking
   domains containing paths or queries fail the check. Verify enum values,
   remaining domain syntax and reason codes separately.
   Never choose a reason from an API name alone.
4. For each protected resource compare actual access and denial paths with
   the final Info.plist and localized InfoPlist.strings. Test the displayed
   purpose in the selected locales. Inspect debug endpoints, feature flags
   and placeholders in the release configuration before reporting them.
5. On the Mac inspect each signed bundle privately with
   `codesign -d --entitlements :- "$BUNDLE"`. When present decode its
   embedded profile with `security cms -D -i "$PROFILE"`. Compare effective
   entitlements, app identifier, team, groups, platform and environment
   with the intended capabilities and profile grants. Account for wildcards
   and distribution signing changes. Follow
   [signing setup](../../appstore-signing-setup/SKILL.md) for mismatches.
   Missing signing evidence stays unverified. Keep device lists and profile
   contents private.
