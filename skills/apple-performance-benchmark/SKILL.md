---
name: apple-performance-benchmark
description: Benchmark Apple app builds A/B on a physical device with Instruments and report frame, GPU, hang or signpost interval p95, p99 and worst values.
---

# Apple performance benchmark

## Quick use

Set `SKILL_DIR` to this skill folder. These commands only read files.

```bash
M="$SKILL_DIR/scripts/trace_metrics.py"
python3 "$M" toc --xml toc.xml
python3 "$M" table --xml export.xml --schema displayed-surfaces-interval --budget 16.67
python3 "$M" frames intervals.txt --unit ms --strict-lines --budget 16.67
python3 "$M" frames log.json --unit s --json-path run.timestamps --timestamps --json
```

Export XML with `xcrun xctrace export --input "$TRACE" --toc` or `--xpath`.
`--strict-lines` takes exactly one number per line. `--json-path` reads a
numeric array at dotted keys, with list indexes as numbers. Units are
always explicit. Exit status 2 means rejected or incomplete input.

For an existing trace or exported data skip to [extract metrics](#extract-metrics).
Pick the template from the [instrument table](../../shared/cpu-profiling.md#choose-an-instrument).
For a single hotspot or hang use that guide alone. Do not install or launch
builds unless the user asked for a new measurement.

## Plan the workload

For a new iPhone measurement, consult
[iPhone Developer Settings](../iphone-developer-settings/SKILL.md).
Before each run use `--recover` on the selected phone or wrap the workload
with `--temporary` for required instrumentation. Include `metal-hud` for HUD
metrics. Match instrumentation across runs and report unknown conditions.

Fix one segment the user cares about, such as a busy screen, a scroll or
an import. Drive it the same way each run: a UI test, a replay, a fixed
seed or a scripted path. Bracket it with an `os_signpost` interval
or Points of Interest event so every run can be windowed alike.

Keep these identical for A and B and record them:

- Device model, OS build, Xcode and Instruments version.
- Release configuration, the same quality and refresh rate settings,
  data set and account state. Launch without the debugger attached.
- Low Power Mode off unless it is the variable under test. Check it in
  Settings or with `ProcessInfo.isLowPowerModeEnabled` in the app.
- Brightness, sound, network and charging state. Close other apps.
- Thermal state Nominal at the start. Cool the device between runs.
  Keep the Thermal State track and report any run that leaves Nominal.
  `ProcessInfo.thermalState` is a category, not a temperature in degrees.

Discard one warm-up run. Interleave variants as A B B A and repeat until
the spread is clear, at least three runs each. Use a fresh output path
or `--run-name` per run. Fixed time limits help, but the signpost window
is what makes runs comparable. Record through the
[shared helper](../../shared/cpu-profiling.md#record-only-when-needed),
which removes its private TMPDIR after each run. Set `SKILL_DIR` to this
skill folder first.

```bash
python3 "$SKILL_DIR/../../shared/apple.py" record --template 'Time Profiler' --instrument Display \
  --instrument 'Thermal State' --device "$DEVICE" --attach "$APP" --time-limit 30s --output "$TRACE"
```

Some templates record in windowed mode and keep only the last seconds.
Check `recording-mode` in the table of contents and make sure the segment
falls inside the kept window. Simulator timings are not device results.

## Extract metrics

Set `SKILL_DIR` to this skill folder. List runs, recording settings and
table schemas, then summarize one explicit column of one schema.

```bash
python3 "$SKILL_DIR/scripts/trace_metrics.py" toc --trace "$TRACE"
python3 "$SKILL_DIR/scripts/trace_metrics.py" table --trace "$TRACE" --run 1 \
  --schema displayed-surfaces-interval --column duration \
  --from 2s --to 22s --budget 16.67 --json
```

The helper exports the table with `xctrace export --xpath`, resolves
`ref` cells and fails on missing or open values, unknown columns, empty
or ambiguous tables. A wrong column name lists the available ones. Use
`--table-attr KEY=VALUE` from the TOC to pick one of several tables,
`--where COLUMN=VALUE` or `COLUMN~TEXT` to filter and `--group-by` to
split. Time columns are nanoseconds in the export and printed in `--unit`.
Percentiles use the nearest rank. Below 100 samples p99 is the worst.

| Metric | Schema and column |
| --- | --- |
| Time each frame stayed on screen | `displayed-surfaces-interval` `duration`, filter by `display-name` |
| GPU work | `metal-gpu-intervals` `duration`, group by `channel-name` |
| Hangs | `potential-hangs` `duration`, group by `hang-type` |
| Signposted phases | the signpost interval table in the TOC, group by `name` |
| Thermal state | `device-thermal-state-intervals` `duration`, group by `thermal-state` |

Confirm the schema exists in each trace. Names vary by template and
release. Use the signpost start and end for `--from` and `--to`. Hitch
tables count hitches, not all frames. Report them separately.

For frame data logged by the app, one value per line or separated by
commas, pass the unit explicitly. Use `--timestamps` for presentation
times and `--expect-count` with the known number of intervals.

```bash
python3 "$SKILL_DIR/scripts/trace_metrics.py" frames "$FRAMES" --unit ms \
  --timestamps --budget 8.33 --budget 16.67
```

## Compare

Compare per run medians, p95, p99, worst and over-budget counts for each
variant. Claim a change only when every B run beats every A run in the
same direction or the gap clearly exceeds run-to-run spread. Report
device, settings, thermal and Low Power state, run count, segment,
schema, column, units and any rejected or excluded runs. Compare CPU, GPU,
memory and power on the same segment where recorded. Disclose quality or
resolution reductions and missing tracks. A lower frame time alone cannot
establish energy savings.
