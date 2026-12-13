"""Compare private benchmark_builds.py artifacts without exporting paths or build flags."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shlex
import statistics
import sys


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or type(data.get("exit_code")) is not int
            or data["exit_code"] != 0 or "preparation_failure" in data):
        raise ValueError("Incomplete or failed benchmark")
    if data["schema_version"] != "1.4.0":
        raise ValueError("Recollect with the current benchmark helper")
    build, env = data["build"], data["environment"]
    identity = {k: build[k] for k in ("entrypoint", "path", "scheme", "configuration", "destination")}
    identity.update({k: env[k] for k in ("host", "macos_version", "xcode_version", "cwd")})
    if any(not isinstance(v, str) or not v.strip() or v == "unknown" for v in identity.values()):
        raise ValueError("Missing environment or explicit build destination")
    command = shlex.split(build["command"])
    if not command or command[0] != "xcodebuild":
        raise ValueError("Missing xcodebuild command")
    if "-derivedDataPath" in command:
        index = command.index("-derivedDataPath")
        if command[index + 1] != build["derived_data_path"]:
            raise ValueError("Inconsistent DerivedData metadata")
        command[index + 1] = "<private>"
    identity["command"] = command
    identity["notes"] = data["notes"]
    phases = {}
    runs = data["runs"]
    if set(runs) not in ({"clean", "incremental"}, {"clean", "incremental", "cached_clean"}):
        raise ValueError("Unexpected benchmark phases")
    for group, samples in runs.items():
        if not isinstance(samples, list) or not samples:
            raise ValueError("Empty phase")
        expected = {"clean": "clean", "cached_clean": "cached-clean",
                    "incremental": "incremental" if data["notes"] else "zero-change"}[group]
        durations = []
        ids = set()
        for row in samples:
            duration = row["duration_seconds"]
            if (row["build_type"] != expected or row["success"] is not True
                    or row["exit_code"] != 0 or type(duration) not in (float, int)
                    or not math.isfinite(duration) or duration <= 0 or row["id"] in ids):
                raise ValueError("Invalid, duplicated or failed run")
            ids.add(row["id"])
            durations.append(duration)
        if len(samples) != data["summary"][group]["count"]:
            raise ValueError("Incomplete run set")
        phases[expected] = {
            "count": len(samples), "median": statistics.median(durations),
            "min": min(durations), "max": max(durations),
            "timing_rows": all(bool(row.get("timing_summary_categories")) for row in samples),
        }
    return identity, phases


def compare(before, after):
    left, first = load(before)
    right, second = load(after)
    mismatches = [key for key in left if left[key] != right[key]]
    if first.keys() != second.keys():
        mismatches.append("phases")
    if mismatches:
        raise ValueError("Inputs differ in " + ", ".join(mismatches))
    report = []
    for phase in sorted(first):
        a, b = first[phase], second[phase]
        delta = b["median"] - a["median"]
        cautions = []
        if min(a["count"], b["count"]) < 3:
            cautions.append("few samples")
        if a["count"] != b["count"]:
            cautions.append("different counts")
        if a["min"] <= b["max"] and b["min"] <= a["max"]:
            cautions.append("ranges overlap")
        if not (a["timing_rows"] and b["timing_rows"]):
            cautions.append("missing task evidence")
        if phase == "incremental":
            cautions.append("verify source recompilation")
        report.append({"phase": phase, "before": a, "after": b, "delta_seconds": round(delta, 4),
                       "delta_percent": round(100 * delta / a["median"], 2), "cautions": cautions})
    return report


def render(rows):
    def stats(r):
        return f"{r['median']:.3f} [{r['min']:.3f}, {r['max']:.3f}] n={r['count']}"

    print("# Build wall time\n")
    print("Seconds as median [min, max]. Negative deltas mean faster builds.\n")
    print("| Phase | Before | After | Change | Evidence limits |")
    print("| --- | --- | --- | --- | --- |")
    for row in rows:
        print(f"| {row['phase']} | {stats(row['before'])} | {stats(row['after'])} | "
              f"{row['delta_seconds']:+.3f}s ({row['delta_percent']:+.2f}%) | "
              f"{', '.join(row['cautions']) or 'Check cache state and source changes'} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        rows = compare(args.before, args.after)
    except (OSError, KeyError, TypeError, IndexError, ValueError, OverflowError) as error:
        print(str(error) if type(error) is ValueError else "Unreadable benchmark data", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        render(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
