#!/usr/bin/env python3

import argparse
import json
import os
import platform
import re
import secrets
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


def add_build_arguments(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--workspace", help="Path to the .xcworkspace file")
    group.add_argument("--project", help="Path to the .xcodeproj file")
    group.add_argument("--package", action="store_true", help="Use the standalone Package.swift in this directory")
    parser.add_argument("--scheme", required=True, help="Scheme to build")
    parser.add_argument("--configuration", default="Debug", help="Build configuration")
    parser.add_argument("--destination", help="xcodebuild destination string")
    parser.add_argument("--derived-data-path", help="DerivedData path override")
    parser.add_argument("--output-dir", default=".build-benchmark", help="Output directory for artifacts")
    parser.add_argument("--extra-arg", action="append", default=[], help="Additional xcodebuild argument (repeatable)")


def parse_build_arguments(parser: argparse.ArgumentParser) -> argparse.Namespace:
    args = parser.parse_args()
    if args.package:
        if not Path("Package.swift").is_file():
            parser.error("--package requires Package.swift in the current directory")
        for path in Path.cwd().iterdir():
            if path.suffix.lower() in {".xcodeproj", ".xcworkspace"}:
                parser.error(f"--package is ambiguous with {path.name}. Select --project or --workspace explicitly")
        if any(arg.partition("=")[0] in {"-project", "-workspace"} for arg in args.extra_arg):
            parser.error("--package cannot be combined with a project or workspace override")
    return args


def build_identity(args: argparse.Namespace) -> Dict[str, str]:
    return {
        "entrypoint": "package" if args.package else "workspace" if args.workspace else "project",
        "path": args.workspace or args.project or "Package.swift",
        "scheme": args.scheme,
        "configuration": args.configuration,
        "destination": args.destination or "",
    }


def artifact_name(scheme: str) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^a-z0-9_-]+", "-", scheme.lower()).strip("-")[:64] or "scheme"
    return f"{timestamp}-{slug}-{secrets.token_hex(6)}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark Xcode clean and incremental builds.")
    add_build_arguments(parser)
    parser.add_argument("--repeats", type=int, default=3, help="Measured runs per build type")
    parser.add_argument("--skip-warmup", action="store_true", help="Skip the validation build")
    parser.add_argument(
        "--touch-file",
        help="Path to a source file to touch before each incremental build. "
        "Check compiler tasks to verify whether changing the timestamp triggered a rebuild.",
    )
    parser.add_argument(
        "--no-cached-clean",
        action="store_true",
        help="Skip cached clean builds even when COMPILATION_CACHE_ENABLE_CACHING is detected.",
    )
    args = parse_build_arguments(parser)
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    if args.touch_file and not Path(args.touch_file).is_file():
        parser.error(f"--touch-file must name an existing file: {args.touch_file}")
    return args


def command_base(args: argparse.Namespace, derived_data_path: Optional[str]) -> List[str]:
    command = ["xcodebuild"]
    if args.workspace:
        command.extend(["-workspace", args.workspace])
    if args.project:
        command.extend(["-project", args.project])
    command.extend(["-scheme", args.scheme, "-configuration", args.configuration])
    if args.destination:
        command.extend(["-destination", args.destination])
    if derived_data_path:
        command.extend(["-derivedDataPath", derived_data_path])
    command.extend(args.extra_arg)
    return command


_TIMING_ROW = re.compile(
    r"(?P<name>.+?)\s*(?:\((?P<tasks>\d+) tasks?\))?\s*"
    r"\|\s*(?P<seconds>\d+(?:\.\d+)?) seconds?"
)


def parse_timing_summary(output: str) -> List[Dict]:
    categories: Dict[str, Dict] = {}
    in_summary = False
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if line == "Build Timing Summary":
            in_summary = True
        elif line.startswith("** BUILD"):
            in_summary = False
        elif not in_summary:
            continue
        match = _TIMING_ROW.fullmatch(line)
        if match:
            name = match["name"].strip()
            category = categories.setdefault(name, {"name": name, "seconds": 0.0})
            category["seconds"] = round(category["seconds"] + float(match["seconds"]), 3)
            if match["tasks"]:
                category["task_count"] = category.get("task_count", 0) + int(match["tasks"])
    return sorted(categories.values(), key=lambda category: category["seconds"], reverse=True)


_SWIFT_SETTINGS = {
    "-module-name": "module",
    "-target": "target",
    "-swift-version": "language_mode",
    "-language-mode": "language_mode",
    "-default-isolation": "default_isolation",
    "-strict-concurrency": "strict_concurrency",
    "-enable-upcoming-feature": "upcoming_features",
}


def swift_driver_settings(output: str) -> List[Dict]:
    """Sample explicit settings from Xcode's Swift driver lines. Never expand @files."""
    settings = []
    for line in output.splitlines():
        if "swiftc" not in line or "-module-name" not in line or len(line) > 262144:
            continue
        command = line.lstrip().removeprefix("builtin-SwiftDriver -- ")
        if command.startswith("builtin-"):
            continue
        try:
            args = shlex.split(command)
        except ValueError:
            continue
        if not args or Path(args[0]).name != "swiftc":
            continue
        record = {}
        tokens = iter(args[1:])
        for token in tokens:
            if token in {"-Xcc", "-Xlinker", "-Xfrontend", "-Xllvm"}:
                next(tokens, None)
                continue
            if token == "-explicit-module-build":
                record["explicit_module_build"] = True
            key, equals, value = token.partition("=")
            field = _SWIFT_SETTINGS.get(key)
            if field is None:
                continue
            if not equals:
                value = next(tokens, "")
            if not value or value.startswith("-") or len(value) > 256:
                continue
            if field == "upcoming_features":
                features = record.setdefault(field, [])
                if len(features) < 32 and value not in features:
                    features.append(value)
            else:
                record[field] = value
        if "module" in record and record not in settings:
            settings.append(record)
            if len(settings) == 32:
                break
    return settings


def run_command(command: List[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="surrogateescape")
    except OSError as error:
        code = 127 if isinstance(error, FileNotFoundError) else 126
        return subprocess.CompletedProcess(command, code, "", str(error))


def save_log(path: Path, result: subprocess.CompletedProcess) -> None:
    path.write_text(result.stdout + result.stderr, errors="surrogateescape")


def stats_for(runs: List[Dict[str, object]]) -> Dict[str, Optional[float]]:
    durations = [run["duration_seconds"] for run in runs if run.get("success")]
    return {
        "count": len(durations),
        "min_seconds": round(min(durations), 3) if durations else None,
        "max_seconds": round(max(durations), 3) if durations else None,
        "median_seconds": round(statistics.median(durations), 3) if durations else None,
        "average_seconds": round(statistics.fmean(durations), 3) if durations else None,
    }


def xcode_version() -> str:
    result = run_command(["xcodebuild", "-version"])
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def measure_build(
    base_command: List[str],
    artifact_stem: str,
    output_dir: Path,
    build_type: str,
    run_index: int,
) -> Dict[str, object]:
    build_command = [*base_command, "build", "-showBuildTimingSummary"]
    started = time.perf_counter()
    result = run_command(build_command)
    elapsed = round(time.perf_counter() - started, 3)
    log_path = output_dir / f"{artifact_stem}-{build_type}-{run_index}.log"
    save_log(log_path, result)
    output = result.stdout + "\n" + result.stderr
    return {
        "id": f"{build_type}-{run_index}",
        "build_type": build_type,
        "duration_seconds": elapsed,
        "success": result.returncode == 0,
        "exit_code": result.returncode,
        "command": shlex.join(build_command),
        "raw_log_path": str(log_path),
        "timing_summary_categories": parse_timing_summary(output),
        "swift_driver_settings": swift_driver_settings(output),
    }


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    artifact_stem = artifact_name(args.scheme)
    base_command = command_base(args, args.derived_data_path)

    preparation_failure = {}

    def prepare(command: List[str], stage: str) -> subprocess.CompletedProcess:
        result = run_command(command)
        if result.returncode or command[-1] == "clean":
            path = output_dir / f"{artifact_stem}-{stage}.log"
            save_log(path, result)
            if result.returncode:
                preparation_failure.update(stage=stage, raw_log_path=str(path))
        return result

    runs: Dict[str, list] = {"clean": [], "incremental": []}
    exit_code = 0
    if not args.skip_warmup:
        exit_code = prepare([*base_command, "build"], "warmup").returncode

    for index in range(1, args.repeats + 1):
        if exit_code:
            break
        clean_result = prepare([*base_command, "clean"], f"clean-prep-{index}")
        if clean_result.returncode != 0:
            exit_code = clean_result.returncode
            break
        run = measure_build(base_command, artifact_stem, output_dir, "clean", index)
        runs["clean"].append(run)
        if not run["success"]:
            exit_code = run["exit_code"]
            break

    incremental_label = "incremental" if args.touch_file else "zero-change"
    if not exit_code:
        for index in range(1, args.repeats + 1):
            if args.touch_file:
                os.utime(args.touch_file, None)
            run = measure_build(base_command, artifact_stem, output_dir, incremental_label, index)
            runs["incremental"].append(run)
            if not run["success"]:
                exit_code = run["exit_code"]
                break

    if not exit_code and not args.no_cached_clean:
        settings = prepare([*base_command, "-showBuildSettings"], "settings")
        if settings.returncode != 0:
            exit_code = settings.returncode
        elif re.search(r"^\s*COMPILATION_CACHE_ENABLE_CACHING\s*=\s*YES\s*$", settings.stdout, re.MULTILINE):
            runs["cached_clean"] = []
            with tempfile.TemporaryDirectory(prefix="xcode-bench-") as temp_dir:
                derived_data = Path(temp_dir) / "DerivedData"
                cache_path = Path(temp_dir) / "CompilationCache.noindex"
                cached_command = [
                    *command_base(args, str(derived_data)),
                    f"COMPILATION_CACHE_CAS_PATH={cache_path}",
                ]
                warmup = prepare([*cached_command, "build"], "cached-clean-warmup")
                if warmup.returncode != 0:
                    exit_code = warmup.returncode
                else:
                    for index in range(1, args.repeats + 1):
                        if derived_data.exists():
                            shutil.rmtree(derived_data)
                        run = measure_build(cached_command, artifact_stem, output_dir, "cached-clean", index)
                        runs["cached_clean"].append(run)
                        if not run["success"]:
                            exit_code = run["exit_code"]
                            break

    summary = {phase: stats_for(phase_runs) for phase, phase_runs in runs.items()}
    artifact = {
        "schema_version": "1.4.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "exit_code": exit_code,
        "build": {
            **build_identity(args),
            "derived_data_path": args.derived_data_path or "",
            "command": shlex.join(base_command),
        },
        "environment": {
            "host": platform.node(),
            "macos_version": platform.platform(),
            "xcode_version": xcode_version(),
            "cwd": os.getcwd(),
        },
        "runs": runs,
        "summary": summary,
        "notes": [f"touch-file: {args.touch_file}"] if args.touch_file else [],
    }

    if preparation_failure:
        artifact["preparation_failure"] = preparation_failure
    artifact_path = output_dir / f"{artifact_stem}.json"
    artifact_path.write_text(json.dumps(artifact, indent=2) + "\n")

    print(f"Saved benchmark artifact: {artifact_path}")
    if exit_code:
        if preparation_failure:
            sys.stderr.write(f"{preparation_failure['stage']} failed. See {preparation_failure['raw_log_path']}\n")
        for phase_runs in runs.values():
            for run in phase_runs:
                if not run["success"]:
                    sys.stderr.write(f"{run['id']} failed. See {run['raw_log_path']}\n")
        return exit_code

    labels = {"clean": "Clean", "incremental": incremental_label.capitalize(), "cached_clean": "Cached clean"}
    for phase, stats in summary.items():
        print(f"{labels[phase]} median: {stats['median_seconds']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
