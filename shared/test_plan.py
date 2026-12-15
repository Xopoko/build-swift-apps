#!/usr/bin/env python3
"""Run an already chosen Swift test sequence, stopping at uncertain evidence."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import tempfile
from typing import Optional
from urllib.parse import unquote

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
    selectors: tuple = ()
    arguments: tuple = ()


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
    scope.add_argument("--only", type=literal, action="append", help="Xcode test identifier (repeatable)")
    scope.add_argument("--all", action="store_true", help="Use the entire selected plan")
    xcode.add_argument("--expect-argument", action="append", default=[], metavar="ID=LABEL",
                       help="Verify an argument name for an exact --only method (repeatable)")
    for runner in (swift, xcode):
        runner.add_argument("--configuration", type=literal)
        runner.add_argument("--dry-run", action="store_true", help="Preview exact commands only")
    # argparse silently replaces earlier values, which could drop a test scope.
    seen = set()
    for arg in argv:
        if arg.startswith("--"):
            option = arg.partition("=")[0]
            if option in seen and option not in ("--only", "--expect-argument"):
                parser.error(f"{option} can only be supplied once")
            seen.add(option)
    args = parser.parse_args(argv)
    if args.runner == "swiftpm" and args.focus == args.suite:
        parser.error("identical filters need only a single swift test")
    if args.runner == "xcode":
        selectors = args.only or []
        if len(set(selectors)) != len(selectors) or any(
                s.startswith("@") or "" in s.split("/") or "\n" in s for s in selectors):
            parser.error("supply distinct literal test identifiers")
        if len(set(args.expect_argument)) != len(args.expect_argument):
            parser.error("expected argument labels must be distinct within a method")
        for item in args.expect_argument:
            test, _, label = item.partition("=")
            if test not in selectors or not label:
                parser.error("--expect-argument requires an explicit --only ID and a nonempty label")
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
    selectors = tuple(args.only or ())
    base += tuple("-only-testing:" + test for test in selectors)
    bundle = str(directory / "Tests.xcresult")
    steps = ()
    if args.split_build:
        steps = (Step("build", base + ("build-for-testing",)),)
    action = "test-without-building" if steps else "test"
    steps += (
        Step("test", base + ("-resultBundlePath", bundle, action),
             Guard("build", "build-complete") if steps else None),
        Step("summary", ("xcrun", "xcresulttool", "get", "test-results", "summary", "--path", bundle),
             Guard("test", "bundle-ready")),
    )
    if selectors:
        steps += (Step("selection", ("xcrun", "xcresulttool", "get", "test-results", "tests", "--path", bundle),
                       Guard("summary", "tests-complete"), selectors, tuple(args.expect_argument)),)
    return steps


def bundle_json(log, limit):
    log.seek(0)
    try:
        raw = log.read(limit + 1)
        data = json.loads(raw) if len(raw) <= limit else None
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def bundle_summary(log):
    # The full object can contain device identifiers and per-test details.
    data = bundle_json(log, 4 * 1024 * 1024)
    fields = ("totalTestCount", "passedTests", "failedTests", "skippedTests", "expectedFailures")
    if any(type(data.get(k)) is not int or data[k] < 0 for k in fields):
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


def bundle_selection(step, log):
    """Check the executed tree. Never use display titles as test identifiers."""
    data = bundle_json(log, 32 * 1024 * 1024)
    for key in ("devices", "testPlanConfigurations"):
        values = data.get(key, [])
        if not isinstance(values, list) or len(values) > 1:
            return {"diagnostics": ["Verify the selected tests per device and test plan configuration."]}
    missing = set(step.selectors)
    expected = dict.fromkeys(step.arguments, 0)

    def visit(nodes, target=None, case=None):
        if not isinstance(nodes, list):
            raise ValueError
        for node in nodes:
            if not isinstance(node, dict):
                raise ValueError
            kind = node.get("nodeType")
            children = node.get("children", [])
            if kind in ("Test Plan", "Unit test bundle", "UI test bundle", "Test Suite",
                        "Device", "Test Plan Configuration") and node.get("result", "Passed") != "Passed":
                raise ValueError
            if kind in ("Unit test bundle", "UI test bundle"):
                visit(children, node.get("name"))
                continue
            if kind in ("Test Case", "Arguments", "Test Case Run", "Repetition"):
                if node.get("result") != "Passed":
                    raise ValueError
            if kind == "Test Case":
                identifier = node.get("nodeIdentifier")
                if not isinstance(target, str) or not target or not isinstance(identifier, str) or not identifier:
                    raise ValueError
                path = target + "/" + identifier
                # XCTest may print testOne() while its selector URL ends in testOne.
                url = node.get("nodeIdentifierURL", "")
                if path.endswith("()") and isinstance(url, str) and unquote(url).endswith("/" + path[:-2]):
                    missing.discard(path[:-2])
                # A suite or target matches a complete path component only.
                prefix = path
                while prefix:
                    missing.discard(prefix)
                    prefix = prefix.rpartition("/")[0]
                visit(children, target, path)
                continue
            if kind == "Arguments" and case and isinstance(node.get("name"), str):
                label = case + "=" + node["name"]
                if label in expected:
                    expected[label] += 1
            visit(children, target, case)

    try:
        visit(data.get("testNodes"))
    except (ValueError, RecursionError):
        return {"diagnostics": ["Incomplete or non-passing test tree. Inspect the result bundle."]}
    if missing:
        ids = ", ".join(sorted(missing)[:3])[:300]
        return {"diagnostics": [f"Unverified selectors ({len(missing)}): {ids}"]}
    if any(count != 1 for count in expected.values()):
        return {"diagnostics": ["Expected test arguments are missing or ambiguous. Inspect the result bundle."]}
    return {"status": "tests-complete", "verified": len(step.selectors)}


def observe(step, log, code):
    if step.id in ("summary", "selection"):
        # Partial JSON can include private test arguments and lines resembling diagnostics.
        if code:
            return {"exit": code, "log": log.name, "status": "unknown",
                    "diagnostics": ["Result bundle query failed. Inspect its private log."]}
        evidence = bundle_summary(log) if step.id == "summary" else bundle_selection(step, log)
        return {"exit": 0, "log": log.name, "status": "unknown", **evidence}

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
    if "verified" in last:
        result["verified_selectors"] = last["verified"]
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
