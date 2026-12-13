#!/usr/bin/env python3
"""Run an already chosen Swift test sequence, stopping at uncertain evidence."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import tempfile
from typing import Optional

from build_summary import run_command, summarize


@dataclass(frozen=True)
class Guard:
    id: str
    status: str


@dataclass(frozen=True)
class Step:
    id: str
    argv: tuple
    requires: Optional[Guard] = None


def literal(value):
    if not value.strip() or value.startswith("-"):
        raise argparse.ArgumentTypeError("expected a nonempty value, not an option")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    runners = parser.add_subparsers(dest="runner", required=True)
    swift = runners.add_parser("swiftpm", help="Run a focus filter, then a chosen suite.",
                               allow_abbrev=False)
    swift.add_argument("--focus", required=True, type=literal, help="SwiftPM test regex")
    scope = swift.add_mutually_exclusive_group(required=True)
    scope.add_argument("--suite", type=literal, help="Second SwiftPM test regex")
    scope.add_argument("--all", action="store_true", help="Run the full package after the focus")
    xcode = runners.add_parser("xcode", help="Test, then verify the new result bundle.",
                               allow_abbrev=False)
    source = xcode.add_mutually_exclusive_group()
    source.add_argument("--workspace", type=literal)
    source.add_argument("--project", type=literal)
    xcode.add_argument("--scheme", required=True, type=literal)
    xcode.add_argument("--destination", required=True, type=literal)
    xcode.add_argument("--test-plan", type=literal)
    xcode.add_argument("--derived-data", type=literal)
    xcode.add_argument("--split-build", action="store_true",
                       help="Separate build-for-testing and test-without-building")
    scope = xcode.add_mutually_exclusive_group(required=True)
    scope.add_argument("--only", type=literal, help="Xcode test identifier")
    scope.add_argument("--all", action="store_true", help="Use the entire selected plan")
    for runner in (swift, xcode):
        runner.add_argument("--configuration", type=literal)
        runner.add_argument("--dry-run", action="store_true", help="Preview exact commands only")
    # argparse silently replaces earlier values, which could drop a test scope.
    seen = set()
    for arg in argv:
        if arg.startswith("--"):
            option = arg.partition("=")[0]
            if option in seen:
                parser.error(f"{option} can only be supplied once")
            seen.add(option)
    args = parser.parse_args(argv)
    if args.runner == "swiftpm" and args.focus == args.suite:
        parser.error("identical filters need only a single swift test")
    return args


def plan(args, directory):
    # Freeze all arguments before the first tool runs. No action comes from a log.
    if args.runner == "swiftpm":
        base = ("swift", "test")
        if args.configuration:
            base += ("--configuration", args.configuration)
        suite = base if args.all else base + ("--filter", args.suite)
        return (Step("focus", base + ("--filter", args.focus)),
                Step("suite", suite, Guard("focus", "tests-complete")))

    base = ("xcodebuild", "-scheme", args.scheme, "-destination", args.destination)
    for flag, value in (("-workspace", args.workspace), ("-project", args.project),
                        ("-configuration", args.configuration), ("-testPlan", args.test_plan),
                        ("-derivedDataPath", args.derived_data)):
        if value:
            base += (flag, value)
    if args.only:
        base += ("-only-testing:" + args.only,)
    bundle = str(directory / "Tests.xcresult")
    steps = ()
    if args.split_build:
        steps = (Step("build", base + ("build-for-testing",)),)
    action = "test-without-building" if steps else "test"
    return steps + (
        Step("test", base + ("-resultBundlePath", bundle, action),
             Guard("build", "build-complete") if steps else None),
        Step("summary", ("xcrun", "xcresulttool", "get", "test-results", "summary", "--path", bundle),
             Guard("test", "bundle-ready")),
    )


def bundle_summary(log):
    # The full object can contain device identifiers and per-test details.
    log.seek(0)
    try:
        raw = log.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            return {}
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    fields = ("totalTestCount", "passedTests", "failedTests", "skippedTests", "expectedFailures")
    if not isinstance(data, dict) or any(type(data.get(k)) is not int or data[k] < 0 for k in fields):
        return {}
    result = {"counts": {k: data[k] for k in fields}}
    if data["failedTests"] or data.get("result") == "Failed":
        result["status"] = "failed"
    elif data.get("runtimeWarnings"):
        # A Swift Testing warning can be present in an otherwise passing bundle.
        result["diagnostics"] = ["Inspect runtimeWarnings in the result bundle."]
    elif (data.get("result") == "Passed" and data["totalTestCount"] == data["passedTests"] > 0
          and not data["skippedTests"] and not data["expectedFailures"] and not data.get("testFailures")):
        result["status"] = "tests-complete"
    return result


def observe(step, log, code):
    if step.id == "summary" and not code:
        return {"exit": 0, "log": log.name, "status": "unknown", **bundle_summary(log)}

    report = summarize(log, code, testing=step.id != "build", guarded=True)
    if code or report.get("conflict") or report.get("skip"):
        return report
    if step.id == "test":
        bundle = Path(step.argv[-2])
        # Only the read-only summary query can follow an Xcode test action.
        ready = (report.get("xcode_action") == step.argv[-1]
                 and bundle.is_dir() and not bundle.is_symlink())
        report["status"] = "bundle-ready" if ready else "unknown"
    elif step.id == "build":
        if report.get("xcode_action") != "build-for-testing":
            report["status"] = "unknown"
    elif report.get("xcode_action"):
        report["status"] = "unknown"
    return report


def eligible(step, receipt):
    guard = step.requires
    return (receipt is None if guard is None else
            receipt is not None and receipt.get("id") == guard.id
            and receipt.get("exit") == 0 and receipt.get("status") == guard.status)


def execute(steps, directory):
    receipts = []
    trace = directory / "trace.json"
    record = {"cwd": str(Path.cwd()), "steps": [asdict(step) for step in steps], "receipts": receipts}

    def checkpoint():
        with tempfile.NamedTemporaryFile(dir=directory, mode="w", delete=False) as file:
            json.dump(record, file, indent=2)
        Path(file.name).replace(trace)

    checkpoint()
    for step in steps:
        if not eligible(step, receipts[-1] if receipts else None):
            break
        with tempfile.NamedTemporaryFile(dir=directory, prefix=step.id + "-", suffix=".log",
                                         delete=False) as log:
            code = run_command(step.argv, log)
            receipts.append({"id": step.id, **observe(step, log, code)})
        checkpoint()

    last = receipts[-1]
    result = {"status": last["status"], "trace": str(trace)}
    # Xcode console counts can be per target. Prefer the verified bundle totals.
    counts = {r["id"]: r.get("counts") or r.get("reported_counts") or r.get("last_counts") for r in receipts
              if "counts" in r or (r["id"] in ("focus", "suite") and "last_counts" in r)}
    if counts:
        result["counts"] = counts
    if last["status"] != "tests-complete" or len(receipts) != len(steps):
        result["stopped_at"] = last["id"]
        if "skip" in last:
            result["skip"] = last["skip"]
        if last.get("diagnostics"):
            result["diagnostic"] = last["diagnostics"][0]
        elif "test_notice" in last:
            result["diagnostic"] = last["test_notice"]
        return result, last["exit"] or (1 if last["status"] == "failed" else 3)
    return result, 0


def main(argv):
    args = parse_args(argv)
    if args.dry_run:
        with tempfile.TemporaryDirectory(prefix="swift-plan-") as directory:
            print(json.dumps([asdict(step) for step in plan(args, Path(directory))], indent=2))
        return 0
    directory = Path(tempfile.mkdtemp(prefix="swift-plan-")).resolve()
    result, code = execute(plan(args, directory), directory)
    print(json.dumps(result, separators=(",", ":")))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
