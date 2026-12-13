#!/usr/bin/env python3
"""Run one build/test command and print bounded evidence. Keep the raw log local."""

from collections import Counter
import json
import os
import re
import subprocess
import sys
import tempfile


USAGE = """Usage: python3 shared/build_summary.py -- COMMAND [ARG ...]

Run a noninteractive build or test in the current directory without a shell.
Print a JSON summary and return the command's exit code. The private temporary
log contains unredacted combined stdout and stderr. Remove it when done.
"""

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
XCTEST = re.compile(r"^Executed (\d{1,9}) tests?, .*?\b(\d+) failures?\b")
XCTEST_ROOT = re.compile(r"^Test Suite '((?:All|Selected) tests)' (started|passed|failed) at ")
XCTEST_START = re.compile(r"^Test (?:Suite '.+' started at |Case '.+' started\.$)")
SWIFT_TESTING = re.compile(r"^Test run with (\d{1,9}) tests?\b.*?\b(passed|failed)\b")
NO_MATCH = re.compile(r"no (matching test cases|tests found|tests matched)", re.I)
SKIPPED = re.compile(
    r"\b[1-9]\d* tests? skipped\b|^(?:Test|Suite) .+? (?:skipped|was cancell?ed)(?:\s|:|$)", re.I,
)
# A Swift Testing warning can be an XCTest assertion failure in limited interop mode.
TEST_NOTICE = re.compile(r"^(?:Test|Suite) .+? recorded a (?:warning|known issue)\b")
SUMMARY_NOTICE = re.compile(r"\b[1-9]\d* (?:warnings?|known issues?)\b")
XCTEST_PASS = re.compile(r"^Test Case .+ passed \(")
SWIFT_PASS = re.compile(r"^Test (?!run with ).+ passed after ")
XCODE_SUCCESS = {
    "** TEST BUILD SUCCEEDED **": "build-for-testing",
    "** TEST EXECUTE SUCCEEDED **": "test-without-building",
    "** TEST SUCCEEDED **": "test",
}
ERROR = re.compile(
    r"\berror:|\bfatal error\b|\bundefined symbols?\b|"
    r"^Test (?:case|suite) .*? failed\b|^Test .*? (?:recorded an issue|failed after)\b|"
    r"^\*\* .*? (?:FAILED|CANCELL?ED|INTERRUPTED) \*\*|^Command .*? failed\b|^Testing failed:|"
    r"^Unable to find a destination matching the provided destination specifier\b|"
    r"(?:^|: )command not found(?:: .+)?$",
    re.I,
)


def clip(line):
    prefix = line[:320].encode("utf-8")[:320].decode("utf-8", "ignore")
    return "".join(c if c.isprintable() else " " for c in prefix) + ("..." if prefix != line else "")


def summarize(log, exit_code, testing, *, guarded=False):
    # SwiftPM can run several products. Nested XCTest suites repeat their counts.
    report = {"exit": exit_code, "log": log.name}
    errors = []
    built = conflict = False
    passed = Counter()
    counts = {}
    previous = {}
    pending = set()
    open_suite = None
    log.seek(0)
    # A generated compiler invocation can occupy megabytes on a single line.
    for raw in iter(lambda: log.readline(65536), b""):
        line = ANSI.sub("", raw.decode("utf-8", "replace")).strip()
        line = line.lstrip("\u200b\u2714\u2718\u25c7\u279c\u2501\u26a0\ufe0e\ufe0f ").strip()
        if not line:
            continue
        if line in ("Building for debugging...", "Building for production..."):
            pending.add("swiftpm_build")
        if line.startswith("Build complete!"):
            pending.discard("swiftpm_build")
            built = True
        if line.startswith("** BUILD SUCCEEDED **"):
            built = True
        # Xcode can flush "Testing started" after its final action marker.
        if line == "Testing started" and report.get("xcode_action") not in ("test", "test-without-building"):
            pending.add("xcode_test")
        if line in XCODE_SUCCESS:
            action = XCODE_SUCCESS[line]
            conflict |= report.setdefault("xcode_action", action) != action
            if action == "build-for-testing":
                built = True
            else:
                pending.discard("xcode_test")
                testing = True
        root = XCTEST_ROOT.match(line)
        if root and root[2] != "started":
            conflict |= root[2] == "failed" or open_suite not in (None, root[1])
            open_suite = None
        if line.startswith("Test run started") or (root and root[2] == "started"):
            framework = "xctest" if root else "swift_testing"
            if root:
                open_suite = root[1]
            conflict |= framework in pending
            pending.add(framework)
            if framework in counts:
                # Only a new root run closes the preceding product's last summary.
                count = counts.pop(framework)
                previous[framework] = previous.get(framework, 0) + count
                conflict |= guarded and count != passed.pop(framework, 0)
        elif XCTEST_START.match(line):
            pending.add("xctest")
        elif line.startswith(("Test ", "Suite ")) and line.endswith(" started."):
            pending.add("swift_testing")
        if line.startswith(("Test run started", "Test Suite ")):
            testing = True
        if line.endswith(".xcresult"):
            report["result_bundle_hint"] = clip(line)
        xctest = XCTEST.match(line)
        swift = SWIFT_TESTING.match(line)
        if SKIPPED.search(line):
            report.setdefault("skip", clip(line))
        if guarded and XCTEST_PASS.match(line):
            passed["xctest"] += 1
        elif guarded and SWIFT_PASS.match(line):
            passed["swift_testing"] += 1
        if xctest or swift:
            testing = True
            match = xctest or swift
            framework = "xctest" if xctest else "swift_testing"
            # A nested suite can finish before another case crashes or the log ends.
            if swift or open_suite is None:
                pending.discard(framework)
            report["last_" + framework] = clip(line)
            counts[framework] = int(match[1])
            conflict |= match[2] not in ("0", "passed")
        if TEST_NOTICE.match(line) or (swift and SUMMARY_NOTICE.search(line)):
            report.setdefault("test_notice", clip(line))
            conflict = True
        elif NO_MATCH.search(line) or ERROR.search(line):
            conflict = True
            excerpt = clip(line)
            if len(errors) < 6 and excerpt not in errors:
                errors.append(excerpt)
        elif "warning:" in line:
            report.setdefault("first_warning", clip(line))

    conflict |= bool(pending)
    if pending and not errors and not exit_code:
        errors.append("A build or test run started without a matching completion marker.")
    if previous:
        report["reported_counts"] = {
            key: counts.get(key, 0) + previous.get(key, 0) for key in counts.keys() | previous.keys()
        }
    if guarded and counts:
        report["last_counts"] = counts
    if errors:
        report["diagnostics"] = errors
    if guarded and conflict:
        report["conflict"] = True
    status = "unknown"
    if exit_code:
        status = "failed"
    elif not conflict and "skip" not in report:
        positive = {k: v for k, v in counts.items() if v}
        if (positive or any(previous.values())) and (not guarded or positive == dict(passed)):
            status = "tests-complete"
        elif built and not testing:
            status = "build-complete"
    report["status"] = status
    return report


def run_command(command, log):
    """Return a shell-style exit code and keep all output on the build host."""
    try:
        code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
        return 128 - code if code < 0 else code
    except OSError as error:
        # Windows can omit the executable name from process creation errors.
        tool = "" if error.filename else f"{os.path.basename(command[0])!r}: "
        log.write(f"error: {tool}{error}\n".encode("utf-8", "replace"))
        return 127 if isinstance(error, FileNotFoundError) else 126


def main(args):
    if args in (["--help"], ["-h"]):
        print(USAGE)
        return 0
    if len(args) < 2 or args[0] != "--":
        print(USAGE, file=sys.stderr)
        return 2
    command = args[1:]
    testing = any(arg in {"test", "test-without-building"} for arg in command)
    with tempfile.NamedTemporaryFile(prefix="swift-build-", suffix=".log", delete=False) as log:
        code = run_command(command, log)
        summary = json.dumps(summarize(log, code, testing), ensure_ascii=False, indent=2)
        sys.stdout.buffer.write((summary + "\n").encode("utf-8"))
        return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
