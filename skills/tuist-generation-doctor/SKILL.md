---
name: tuist-generation-doctor
description: Diagnose Tuist generation errors and build or launch regressions in generated workspaces.
---

# Tuist Generation Doctor

Use this skill to determine whether a Tuist-generated workspace problem is a
project configuration issue, a dependency wiring issue, or a Tuist bug.

## Triage Route

1. Classify the failure stage:
   - generation: `tuist generate` or `tuist install`
   - build: generated `.xcworkspace` exists but `xcodebuild` fails
   - runtime: app builds but crashes or behaves incorrectly
2. Capture the exact command, Tuist version, Xcode version, platform, scheme,
   and relevant manifest snippets.
3. Reproduce on the project Mac using the repository wrapper or pinned version.
   Check the installed help before adapting commands. Keep lockfiles intact.
4. Reduce to a minimal reproduction before filing or fixing a Tuist-level bug.

## Commands

```bash
cd "$PROJECT_DIR"
tuist version
tuist install
tuist generate --no-open
```

For build-stage failures, use the exact generated workspace. For an iOS simulator build:

```bash
xcodebuild build \
  -workspace "$WORKSPACE" \
  -scheme "$SCHEME" \
  -destination "platform=iOS Simulator,id=$UDID" \
  -derivedDataPath "$PROJECT_DIR/DerivedData"
```

For runtime-stage failures, use the same simulator UDID for the build destination, install, and launch:

```bash
xcrun simctl bootstatus "$UDID" -b &&
  xcrun simctl install "$UDID" "$APP_PATH" &&
  xcrun simctl launch --console-pty "$UDID" "$BUNDLE_ID"
```

## Common Causes

- Missing `tuist install` before generation.
- Source/resource globs that omit files or include Swift files as resources.
- Package product type mismatches: static vs dynamic frameworks/libraries.
- Missing SDK dependencies, entitlements, Info.plist values, or resource bundles.
- Objective-C categories stripped from static dependencies; verify `-ObjC` or
  targeted `-force_load`.
- Generated workspace drift after manifest edits; regenerate before judging.

## When It Looks Like A Tuist Bug

Recheck the minimal reproduction against a newer release without changing the project's pinned version. If it persists, report:

- minimal reproduction archive
- failing command and output
- Tuist/Xcode/macOS versions
- whether generation, build, or runtime fails
- what local configuration causes were ruled out

## Output

Return the failure stage, root cause, exact fix or next command, and proof from
the latest generation/build/launch attempt.
