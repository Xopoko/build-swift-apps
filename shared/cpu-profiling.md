# Inspect CPU samples and hangs

Reuse the requested trace. Keep captures local. For CLI details use
[Apple's xctrace guide](apple-skills.md) if installed. Check `xcrun xctrace help`
and the specific subcommand on the profiling Mac. Use available features
independently of Xcode version.

## Record only when needed

Check `xcrun xctrace list templates`, device and PID. For a running
device app use a fresh output path.

```bash
xcrun xctrace record --template 'Time Profiler' --device "$DEVICE" \
  --attach "$PID" --time-limit 15s --output "$TRACE"
```

Omit the device option for the local Mac. For startup profile from launch
in Instruments. Check recording status, matching symbols and sample presence.

## Inspect an existing run

Select `RUN` with `xcrun xctrace list runs --input "$TRACE"` where supported.
For XML-only tools use the exported table of contents and a matching
`--xpath` query or open Instruments.

```bash
if xcrun xctrace help toc >/dev/null 2>&1; then
  xcrun xctrace toc --input "$TRACE" --run "$RUN"
else
  xcrun xctrace export --input "$TRACE" --toc
fi
```

Use track and detail names from that run. For dynamic tracks resolve
the instance with `list tracks --type`. If `help show` supports these
options, narrow the tree to the interaction. Set `START` and `SPAN`
with units, for example `1s` and `500ms`.

```bash
xcrun xctrace show --input "$TRACE" --run "$RUN" --track "$TRACK" \
  --calltree "$TREE" --time-start "$START" --duration "$SPAN" --format markdown
```

For a freeze only, check `help triage` and confirm **Hangs and Time Profiler**
in the same run. Match the recorded PID or process name.

```bash
xcrun xctrace triage --input "$TRACE" --run "$RUN" --process "$PROCESS" \
  --style hangs --format markdown
```

Treat errors, missing tracks or empty reports as inconclusive. Inspect
stacks and waits manually when needed. Separate self from inclusive time
and compare equivalent runs on the same hardware.
