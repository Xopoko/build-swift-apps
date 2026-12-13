#!/usr/bin/env python3

"""Run a single Xcode build with -Xfrontend diagnostics to find slow type-checking."""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from benchmark_builds import (
    add_build_arguments, artifact_name, build_identity, command_base,
    parse_build_arguments, run_command, save_log, swift_driver_settings,
)

_TYPECHECK_RE = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+): (?P<severity>warning|error): "
    r"(?P<kind>expression|[a-z -]+ '(?P<name>.+)') "
    r"took (?P<ms>\d+)ms to type-check \(limit: \d+ms\)"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run an Xcode build with -Xfrontend type-checking diagnostics."
    )
    add_build_arguments(parser)
    parser.add_argument(
        "--threshold",
        type=int,
        default=100,
        help="Millisecond threshold for -warn-long-function-bodies and "
        "-warn-long-expression-type-checking (default: 100)",
    )
    parser.add_argument("--skip-clean", action="store_true", help="Skip clean before build")
    parser.add_argument(
        "--stats-output",
        action="store_true",
        help="Add -Xfrontend -stats-output-dir to collect detailed compiler statistics.",
    )
    args = parse_build_arguments(parser)
    if args.threshold < 1:
        parser.error("--threshold must be at least 1 millisecond")
    return args


def parse_diagnostics(output: str) -> List[Dict]:
    """Include timing warnings promoted to errors by the project's warning policy."""
    warnings: List[Dict] = []
    seen = set()
    for raw_line in output.splitlines():
        match = _TYPECHECK_RE.match(raw_line.strip())
        if not match:
            continue
        kind = "expression" if match.group("kind") == "expression" else "function-body"
        key = (match.group("file"), match.group("line"), match.group("col"), kind, match.group("severity"))
        if key in seen:
            continue
        seen.add(key)
        warnings.append(
            {
                "file": match.group("file"),
                "line": int(match.group("line")),
                "column": int(match.group("col")),
                "duration_ms": int(match.group("ms")),
                "kind": kind,
                "severity": match.group("severity"),
                "name": match.group("name") or "",
            }
        )
    warnings.sort(key=lambda w: w["duration_ms"], reverse=True)
    return warnings


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    artifact_stem = artifact_name(args.scheme)
    artifact_path = output_dir / f"{artifact_stem}-diagnostics.json"
    base = command_base(args, args.derived_data_path)
    artifact = {
        "schema_version": "1.2.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "type": "compilation-diagnostics",
        "build": build_identity(args),
        "threshold_ms": args.threshold,
    }

    if not args.skip_clean:
        print("Cleaning build products...")
        clean = run_command([*base, "clean"])
        if clean.returncode != 0:
            log_path = output_dir / f"{artifact_stem}-clean.log"
            save_log(log_path, clean)
            artifact.update(
                build_success=False,
                failed_stage="clean",
                exit_code=clean.returncode,
                raw_log_path=str(log_path),
            )
            artifact_path.write_text(json.dumps(artifact, indent=2) + "\n")
            print(f"Saved diagnostics artifact: {artifact_path}")
            print(f"Clean failed. See {log_path}", file=sys.stderr)
            return clean.returncode

    threshold = str(args.threshold)
    swift_flags = (
        f"$(inherited) -Xfrontend -warn-long-function-bodies={threshold} "
        f"-Xfrontend -warn-long-expression-type-checking={threshold}"
    )
    stats_dir = None
    if args.stats_output:
        stats_dir = output_dir.resolve() / f"{artifact_stem}-stats"
        stats_dir.mkdir(parents=True, exist_ok=True)
        swift_flags += f' -Xfrontend -stats-output-dir -Xfrontend "{stats_dir}"'

    build_command = [
        *base,
        "build",
        "-showBuildTimingSummary",
        f"OTHER_SWIFT_FLAGS={swift_flags}",
    ]

    print(f"Building with type-check threshold {threshold}ms...")
    started = time.perf_counter()
    result = run_command(build_command)
    elapsed = round(time.perf_counter() - started, 3)

    log_path = output_dir / f"{artifact_stem}-diagnostics.log"
    save_log(log_path, result)

    output = result.stdout + "\n" + result.stderr
    warnings = parse_diagnostics(output)

    artifact.update({
        "exit_code": result.returncode,
        "build_duration_seconds": elapsed,
        "build_success": result.returncode == 0,
        "raw_log_path": str(log_path),
        "swift_driver_settings": swift_driver_settings(output),
        "warnings": warnings,
        "summary": {
            "total_warnings": len(warnings),
            "function_body_warnings": sum(1 for w in warnings if w["kind"] == "function-body"),
            "expression_warnings": sum(1 for w in warnings if w["kind"] == "expression"),
            "slowest_ms": warnings[0]["duration_ms"] if warnings else 0,
        },
    })

    if result.returncode:
        artifact["failed_stage"] = "build"
    if stats_dir is not None:
        artifact["stats_dir"] = str(stats_dir)

    artifact_path.write_text(json.dumps(artifact, indent=2) + "\n")

    print(f"\nSaved diagnostics artifact: {artifact_path}")
    if result.returncode:
        print(f"Build failed in {elapsed}s. Diagnostics may be partial. See {log_path}", file=sys.stderr)
    else:
        print(f"Build succeeded in {elapsed}s")
    print(f"Captured {len(warnings)} type-check diagnostics above {threshold}ms threshold\n")

    if warnings:
        print(f"{'Duration':>10}  {'Kind':<15}  {'Location'}")
        print(f"{'--------':>10}  {'----':<15}  {'--------'}")
        for w in warnings[:20]:
            loc = f"{w['file']}:{w['line']}:{w['column']}"
            label = w["name"] if w["name"] else "(expression)"
            print(f"{w['duration_ms']:>8}ms  {w['kind']:<15}  {loc}  {label}")
        if len(warnings) > 20:
            print(f"\n  ... and {len(warnings) - 20} more (see {artifact_path})")
    if stats_dir is not None:
        stat_files = list(stats_dir.glob("*.json"))
        print(f"\nCompiler statistics: {len(stat_files)} files written to {stats_dir}")

    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
