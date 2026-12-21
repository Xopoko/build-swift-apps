# Verify the installed product

Compare a built `.app` with its installed copy using the
[product helper](verify_product.py):

```bash
python3 "$PLUGIN_ROOT/shared/verify_product.py" compare "$built_app" "$installed_app" --brief
```

Add `--resource PATH` once per file the change affects. `--brief` prints one
line with each file's result, version, build, identity differences, installed
UUIDs and the proof limits. `show --brief` lists one bundle's files as
`present` or `missing` with their UUIDs. It claims no match. Without
`--brief`, both commands print every hash and UUID.

The helper reads files and prints JSON without local paths. It needs no
Xcode tools. Run it on the build host with `PLUGIN_ROOT` set to this
plugin's absolute root. A matching version string does not prove that a device runs the new code.
Check the built product, the installed copy and the running process.
Each step proves only its own link.

## Compare two bundles

`compare` checks bundle ID, short version, build, executable name and
supported platforms. It checks the main executable, a Debug
`<Executable>.debug.dylib` beside it and each `--resource`. Name the files
the change affects, relative to the `.app` root, for example
`Contents/Resources/defaults.json` on macOS. Xcode Debug builds can keep app
code in the debug dylib behind an unchanged launcher. A resource-only change
can leave every executable identical.
The comparison only covers the reported files. Check each changed embedded
framework or extension binary explicitly with `--resource`, or compare the
extension bundles separately. Require `status == "match"` for byte identity.

| Status | Exit | Meaning |
| --- | --- | --- |
| `match` | 0 | Identity fields equal and every checked file has the same SHA-256. |
| `uuid-match` | 0 | Some Mach-O bytes differ, but every installed slice has the expected `LC_UUID`. |
| `mismatch` | 1 | A field, a file or a slice differs, or a checked file is missing. |
| `inconclusive` | 3 | No evidence: unreadable plist, empty executable, the same bundle twice or no UUID on changed code. |

- `missing-in-expected` or `missing-in-both` means the build did not
  package the file. Check target membership and copy phases, not the install.
- `uuid-match` covers re-signing, which rewrites the signature, and slice
  thinning. Post-link edits such as `strip` also keep the UUID. Rebuilding
  identical inputs can give the same UUID. Treat it as linker identity only.
- Compare bundles before re-signing a copy. Signing changes the executable
  hash and `_CodeSignature`. Leave `--resource` off signing files.
- Copy or `show` the expected product before rebuilding. A later build can
  overwrite it.

## Find the installed copy

- **Simulator:** `xcrun simctl get_app_container "$udid" "$bundle_id" app`
  prints the installed `.app`. Compare it with the product from the build
  log or `xcodebuild -showBuildSettings`. Do not compare a bundle with itself.
- **Physical device:** the installed bundle is not readable from the Mac.
  Use `xcrun devicectl device info apps --device "$device" --bundle-id "$bundle_id" --json-output -`
  for identity and version. Use the JSON from `devicectl device install app` for the
  install result. Prove the code through a running process below.
- **Mac:** find the copy that the app launches, such as a DerivedData
  product, `/Applications` or an archive export. Duplicate copies with
  the same bundle ID can make Launch Services open a different one.

## Prove the running process

An installed bundle proves nothing about a process started before the
install. A running process keeps its loaded image even after the file is
replaced.

- **Mac or Simulator:** get the PID from the launch result or
  `xcrun simctl launch`. `lsof -a -p "$pid" -d txt -Fn` lists the mapped
  executable path. `sample "$pid" 1 -mayDie -file /dev/stdout` lists
  `Binary Images` with the loaded UUIDs. Match them to `show` or `compare`.
  For a Debug build check the `.debug.dylib` image too.
- **Physical device:** use `xcrun devicectl device info processes --device "$device"`
  for the PID and executable path. With the debugger already attached,
  `image list -u -f` prints loaded UUIDs. A new crash report lists them under
  `Binary Images`. Attaching pauses the app. Keep sample output private.

## Source and process provenance

The helper compares products, not source. A match does not prove which
commit or uncommitted edit a build contains. Record the commit, dirty
state, scheme, configuration and destination of the build. Use a fresh
build with the change. Build processing changes many resources, such as
compiled asset catalogs, storyboards and converted plists. Compare a
copied resource with its source only when the build copies it unchanged.
Otherwise check its effect in the [running app](swiftui/verification.md).

Report the strongest link proven, for example "installed `.app` hash
match, running UUID not checked". Never infer the running code from the
version, build number or launch success.
