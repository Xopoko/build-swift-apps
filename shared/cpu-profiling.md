# Profile with Instruments

Reuse the requested trace. Keep captures local. For CLI details use
[Apple's xctrace guide](apple-skills.md) if installed. Check `xcrun xctrace help`
and the specific subcommand on the profiling Mac. Use available features
independently of Xcode version.

## Choose an instrument

Pick the narrowest template that answers the question. Confirm names with
`xcrun xctrace list templates` and `list instruments`. Add a missing one
with `--instrument`, for example `'Thermal State'` or `'Points of Interest'`.

| Question | Template or instrument | Evidence |
| --- | --- | --- |
| CPU hot paths | Time Profiler. CPU Profiler for cycle-based samples across P and E cores. CPU Counters for stalls | Call tree, self and inclusive time |
| GPU cost | Metal System Trace | GPU intervals by channel, command buffers, GPU performance state |
| Frame pacing | Display, Metal System Trace, Animation Hitches | Display track: displayed surfaces and VSyncs. Hitch intervals |
| Hangs | Time Profiler with Hangs. SwiftUI for view updates | Hang intervals with main thread stacks |
| Memory | Allocations, Leaks. VM Tracker for footprint | Persistent growth per repeated cycle, leaked types |
| Energy | Power Profiler on iOS and iPadOS devices. Activity Monitor elsewhere | Subsystem power impact, CPU and GPU usage |
| Disk | File Activity. Data Persistence for SwiftData and Core Data | I/O latency, faults, fetches and saves |
| App phases | Points of Interest, os_signpost, Logging | Signpost intervals for windowing other tracks |
| Throttling | Thermal State | State intervals over the run |

Simulator captures cannot stand in for device GPU, display, thermal or
power results. Measure iOS apps on the physical device. For repeatable A/B numbers use the
[benchmark workflow](../skills/apple-performance-benchmark/SKILL.md).

## Record only when needed

Check `xcrun xctrace list templates`, device and PID. For a running
device app use a fresh output path. Set `PLUGIN_ROOT` to the plugin folder.
Start every recording with the [record helper](xctrace_record.py). It takes
all `xcrun xctrace record` options and keeps the exit status. It prefers
`~/.local/bin/xctrace-record` if installed. Either recorder gets a private
TMPDIR, removed on exit. Files written elsewhere stay.

```bash
python3 "$PLUGIN_ROOT/shared/apple.py" record --template 'Time Profiler' --device "$DEVICE" \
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

## Extract interval metrics

To get counts, p95, p99 and the worst interval from a table, list its
schema and columns with the [trace metrics helper](../skills/apple-performance-benchmark/scripts/trace_metrics.py)
`toc` command, then summarize one explicit column with `table`.
Check `recording-mode` first. A windowed recording keeps only the last
seconds of the run.
