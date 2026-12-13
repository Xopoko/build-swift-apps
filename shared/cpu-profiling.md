# CPU sampling with Instruments

For an existing recording, go straight to the affected time range. Otherwise,
choose a repeatable action and a representative build with matching symbols.
Prefer a device when the question concerns user-visible performance.
Keep captures local. They can contain app data and signposts.

For Instruments CLI work consult the installed [Apple xctrace guide](apple-skills.md)
as needed. Confirm available schemas against the actual trace.

On a Mac with Xcode, verify the template with `xcrun xctrace list templates`.
For a running app, match the PID to the selected device and build before
attaching. Set `DEVICE` to a device listed by `xcrun xctrace list devices`.
Omit `--device "$DEVICE"` when profiling the Mac itself.

```bash
OUT="$(mktemp -d)" || exit 1
xcrun xctrace record --template 'Time Profiler' --device "$DEVICE" \
  --attach "$PID" --time-limit 15s --output "$OUT/Sample.trace" &&
  xcrun xctrace export --input "$OUT/Sample.trace" --toc
```

Exercise the action during recording. For a launch problem start profiling
before launch using the scheme's Profile action. An attachment to a running
process misses early startup. If recording is unavailable, state the
specific limitation and work from any existing trace or sample.

Check process, time range and sample presence in Instruments. The exported
table of contents lists available data. Inspect actual stacks in Instruments
or export a matching table with `--xpath` from that recording. Attribute
self time and inclusive time separately.
Check `xcrun xctrace help export` before scripting a call tree. When
available, use the filtered text or Markdown exports described in the
[Xcode 27.3 notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes).
On XML-only versions keep the table query above. For a stall with sparse CPU
samples, check waits, main-thread dependencies and task lifetimes. Compare
like-for-like recordings and distinguish Simulator evidence from device timing.
