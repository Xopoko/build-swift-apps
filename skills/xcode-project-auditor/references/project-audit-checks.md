# Project audit checks

For unexplained rebuilds, compare a second build with unchanged inputs and a
build after one controlled change. Inspect task backtraces in the scheme's
Build Debugging options when the active Xcode supports them.

- **Planning and dependencies.** Check the selected scheme, dependency order,
  missing edges, unnecessary serialized targets and duplicate module variants.
  Investigate differences between declared inputs and the expanded build log.
- **Scripts.** Find phases running on every build, undeclared inputs or
  outputs and formatters or generators that rewrite identical content.
  Check `.xcfilelist` contents under the active configuration. A guard must
  still handle clean builds, removed files and missing generated output.
- **Packaging.** Look for repeated CodeSign, ValidateEmbeddedBinary,
  ProcessInfoPlistFile, CopySwiftLibs, asset compilation and intent metadata
  tasks. Check what changed upstream before proposing to skip work. Keep
  signing, extension validation, resources and App Intents intact.
- **Assets.** Check timestamps, generated catalogs and target membership.
  Moving assets to separate bundles changes lookup paths. Measure the effect
  of added dependency edges and verify resource loading on each platform.
- **Configuration.** Check [effective build settings](../../../shared/build-optimization/references/build-settings-best-practices.md)
  on the affected targets and trace overrides to their editable source.
- **Generated projects.** Follow the existing generator and lockfile. Change
  manifests or script inputs if needed. Avoid patching generated output.

For any recommendation, point to the measured task and how to verify that
the change shortens the critical path. Label work controlled by the toolchain.
