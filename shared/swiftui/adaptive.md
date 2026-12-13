# Adaptive layouts and iPhone Duo

Use the [Apple resizability skill](../apple-skills.md) for requested
migration of affected screens. A pose check or layout review alone
needs no project-wide scan or edits. See [Duo guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-iphone-duo).
Design for the space the window gets. Avoid selecting an entire interface by
model name, display pixels or physical angle. Keep selection, navigation
path, focus and unsaved content outside branches that change with size.
Prefer native navigation, flexible containers, layout priorities and
safe-area-aware placement. Reevaluate layout while the scene stays alive.

1. Establish a selected record, draft text, scroll position and keyboard
   state. Check compact and expanded sizes and one constrained size with
   large text. Compare reachable controls and actual content.
2. On Duo choose the compatible runtime in Device Hub. Exercise closed,
   partially open and fully open poses in both directions. Check display
   handoff, the visible work area, active sheet and keyboard. Rotation
   does not verify a hinge transition. Check live tool support before
   automating the pose. Use Device Hub for unsupported controls.
3. On iPad test Split View and Stage Manager where available. On Mac move
   between window sizes, fullscreen and multiple windows. Check minimum
   size, inspector visibility and independent restoration.
4. After each transition refresh [display selection](../../skills/ios-simulator-debugger/references/environment.md#display-and-video)
   and the UI hierarchy. Verify the same record, text and destination
   survived without duplicate navigation. Save before/after evidence for
   each tested state. Label preview-only widths and untested poses.
