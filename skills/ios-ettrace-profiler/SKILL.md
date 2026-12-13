---
name: ios-ettrace-profiler
description: Capture or analyze symbolicated ETTrace profiles for iOS Simulator launch, scrolling and navigation.
---

# iOS ETTrace profiling

For a supplied processed recording, go straight to analysis. For CPU
sampling without instrumentation use [Instruments](../../shared/cpu-profiling.md).

## Capture a new trace

Choose one repeatable interaction and a fresh private directory per run.
Set `SKILL_DIR` to this skill folder. Verify `ettrace --help` on the Mac.
Link a matching Simulator `ETTrace.xcframework` only when instrumentation
is in scope. Use a disposable configuration of the app target. Prefer
the project's copy or use the matching [ETTrace release](https://github.com/EmergeTools/ETTrace).

Use [Simulator debugging](../ios-simulator-debugger/SKILL.md) to build,
install and verify the instrumented app. Look for `Starting ETTrace`.
Run one instrumented app at a time because Simulator mode shares a port.
Match dSYM UUIDs to the built app and first-party frameworks.

```bash
RUN_DIR="$(mktemp -d)" || exit 1
DSYMS="$RUN_DIR/dsyms"
"$SKILL_DIR/scripts/collect_ios_dsyms.sh" --app "$APP" --out-dir "$DSYMS"
```

The helper searches the product directory. Add `--search-root DIR` or
`--extra-dsym PATH` for external symbols and `--require-framework NAME`
for each required app framework. With [a split debug layout](https://developer.apple.com/documentation/xcode/understanding-build-product-layout-changes)
the helper requires symbols for the app's `.debug.dylib`. The launcher
can have a different UUID. Stop on missing
or mismatched required symbols. After rebuilding, collect symbols again.

From a terminal, run the chosen mode in the fresh directory.

```bash
cd "$RUN_DIR" && ettrace --simulator --launch --verbose --dsyms "$DSYMS"
```

Omit `--launch` for a running app. For the first launch after installation,
set the Boolean Info.plist key `ETTraceRunAtStartup` to true in the disposable
build, start the runner without `--launch`, then launch from the home screen.
Use `--multi-thread` for background work. Remove only the instrumentation
introduced for this run.

## Analysis

Set `TRACE` to a processed `output_<thread>.json` file from the intended
capture. The analyzer accepts v1.1.x flamegraphs with top-level `nodes`.
A raw `emerge-output/output.json` still needs processing and symbolication.

```bash
python3 "$SKILL_DIR/scripts/analyze_flamegraph_json.py" "$TRACE" --top 10
```

Inspect each relevant thread separately. Check attribution before naming a
hotspot. Inclusive frames overlap. Idle filtering is a heuristic. Report
flow, build, Simulator runtime, thread, capture location, missing symbols
and top self and inclusive frames. Compare only equivalent runs.
