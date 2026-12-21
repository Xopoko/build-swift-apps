#!/usr/bin/env python3
"""Inspect an existing Xcode result bundle through a private copy. Never runs tests."""

import argparse
import json
import math
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, unquote


def clip(line):
    """Bound and flatten a line taken from untrusted tool output."""
    prefix = line[:320].encode("utf-8")[:320].decode("utf-8", "ignore")
    return "".join(c if c.isprintable() else " " for c in prefix) + ("..." if prefix != line else "")


JSON_LIMIT = 32 * 1024 * 1024
LIST_LIMIT = 50
BRIEF_LIMIT = 10
COUNTS = ("totalTestCount", "passedTests", "failedTests", "skippedTests", "expectedFailures")
SUMMARY = ("get", "test-results", "summary")
TESTS = ("get", "test-results", "tests")
METRICS = ("get", "test-results", "metrics")
BUILD = ("get", "build-results")
EXPORT = ("export", "attachments")


class Inconclusive(Exception):
    """The requested evidence could not be established."""


def run(argv, stdout, stderr, timeout):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                          timeout=timeout).returncode


def execute(argv, timeout, label):
    """Return bounded stdout. Keep tool errors short because they can quote test data."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            code = run(argv, out, err, timeout)
        except subprocess.TimeoutExpired:
            raise Inconclusive(f"{label} exceeded {timeout:g} seconds") from None
        except OSError as error:
            raise Inconclusive(f"{label} could not start: {error.strerror}") from None
        if code:
            err.seek(0)
            lines = err.read(4096).decode("utf-8", "replace").strip().splitlines()
            raise Inconclusive(f"{label} exited {code}: {clip(lines[0]) if lines else 'no message'}")
        out.seek(0)
        data = out.read(JSON_LIMIT + 1)
    if len(data) > JSON_LIMIT:
        raise Inconclusive(f"{label} returned more than {JSON_LIMIT} bytes")
    return data


class Tool:
    def __init__(self, timeout):
        self.timeout = timeout
        self.supported = set()
        self._version = None

    @property
    def version(self):
        # Only diagnostics and full output need the version, so skip it otherwise.
        if self._version is None:
            self._version = clip(self.call("version").decode("utf-8", "replace").strip())
        return self._version

    def call(self, *args):
        label = "xcresulttool " + " ".join(args[:3] if args[0] == "get" else args[:2])
        return execute(("xcrun", "xcresulttool", *args), self.timeout, label)

    def require(self, command, *options):
        if (command, options) in self.supported:
            return
        # Help for an unknown subcommand exits 0 and prints its parent instead.
        words = self.call("help", *command).decode("utf-8", "replace").split()
        usage = ["USAGE:", "xcresulttool", *command]
        found = any(words[i:i + len(usage)] == usage for i in range(len(words)))
        missing = [option for option in ("--path", *options) if option not in words]
        if not found or missing:
            raise Inconclusive(f"{self.version} lacks {' '.join(command)} {' '.join(missing)}".strip()
                               + ". Check xcrun xcresulttool help.")
        self.supported.add((command, options))

    def query(self, command, bundle, kind=dict):
        self.require(command)
        try:
            data = json.loads(self.call(*command, "--path", str(bundle)))
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, kind):
            raise Inconclusive(f"{' '.join(command)} returned unexpected JSON")
        return data


def wait_for_exit(pid, timeout):
    """Wait on the kernel's exit event for a process that need not be our child."""
    if not hasattr(select, "kqueue"):
        raise Inconclusive("--owner-pid requires macOS")
    queue = select.kqueue()
    try:
        event = select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD | select.KQ_EV_ONESHOT,
                              select.KQ_NOTE_EXIT)
        try:
            queue.control([event], 0, 0)
        except ProcessLookupError:
            return
        except OSError as error:
            raise Inconclusive(f"Cannot observe process {pid}: {error.strerror}") from None
        if not queue.control(None, 1, timeout):
            raise Inconclusive(f"Process {pid} is still running after {timeout:g} seconds")
    finally:
        queue.close()


def fingerprint(bundle):
    entries = {}
    for path in (bundle, *bundle.rglob("*")):
        info = path.lstat()
        if path.is_symlink():
            # A link could point the copy or a query outside the bundle.
            raise Inconclusive(f"The bundle contains a symbolic link: {path.relative_to(bundle)}")
        entries[str(path.relative_to(bundle))] = (info.st_mode, info.st_size, info.st_mtime_ns)
    return entries


def bundle_path(value):
    path = Path(value)
    if path.suffix != ".xcresult" or path.is_symlink() or not path.is_dir():
        raise Inconclusive(f"Not an .xcresult directory: {path}")
    if not (path / "Info.plist").is_file():
        raise Inconclusive(f"Incomplete bundle, Info.plist is missing: {path}")
    return path.resolve()


def private_copy(source, directory, timeout):
    """Copy first, so any cache written by a query stays out of the input."""
    copy = directory / "Input.xcresult"
    try:
        before = fingerprint(source)
        if sys.platform == "darwin":
            # -c clones on APFS and falls back to a normal copy elsewhere.
            execute(("/bin/cp", "-cRp", str(source), str(copy)), timeout, "Bundle copy")
        else:
            shutil.copytree(source, copy, symlinks=True)
        after = fingerprint(source)
    except OSError as error:
        raise Inconclusive(f"Cannot read the bundle: {error.strerror}") from None
    if before != after:
        raise Inconclusive("The bundle changed while being read. Wait for its owner to exit.")
    return copy


def items(value):
    # The published schema and real output disagree on whether some fields are lists.
    if isinstance(value, dict):
        return [value]
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def walk(nodes, target=None, case=None):
    for node in items(nodes):
        kind = node.get("nodeType")
        owner = node.get("name") if kind in ("Unit test bundle", "UI test bundle") else target
        inner = node if kind == "Test Case" else case
        yield node, owner, inner
        yield from walk(node.get("children"), owner, inner)


def read_tests(tree):
    """Collect results by target/identifier, failure messages and failed repetitions."""
    results, failures, retried = {}, [], set()
    for node, target, case in walk(tree.get("testNodes")):
        if case is None:
            continue
        name = f"{target}/{case.get('nodeIdentifier')}"
        kind = node.get("nodeType")
        if node is case:
            results.setdefault(name, set()).add(node.get("result"))
        elif kind == "Failure Message":
            failure = {"test": name, "message": clip(str(node.get("name", "")))}
            where = node.get("sourceLocation")
            if isinstance(where, dict):
                failure["source"] = f"{where.get('filePath')}:{where.get('lineNumber')}"
            failures.append(failure)
        elif (kind in ("Repetition", "Test Case Run") and node.get("result") == "Failed"
              and case.get("result") == "Passed"):
            retried.add(name)
    for name in retried:
        # A pass that needed a retry is not a verified fix.
        results[name].add("Retried")
    return results, failures, retried


def environments(summary):
    fields = ("platform", "osVersion", "osBuildNumber", "architecture", "modelName")
    found = []
    # Device names and identifiers can be personal. Leave them in the bundle.
    for entry in items(summary.get("devicesAndConfigurations")):
        device = entry.get("device") or {}
        config = entry.get("testPlanConfiguration") or {}
        found.append({**{k: device[k] for k in fields if k in device},
                      "configuration": config.get("configurationName")})
    return found


def read_bundle(tool, copy):
    data = tool.query(SUMMARY, copy)
    if any(type(data.get(key)) is not int or data[key] < 0 for key in COUNTS):
        raise Inconclusive("The summary lacks valid test counts")
    report = {"result": data.get("result"), "counts": {key: data[key] for key in COUNTS},
              "environments": environments(data)}
    if not data["totalTestCount"]:
        return report, {}, []
    results, failures, retried = read_tests(tool.query(TESTS, copy))
    notes = [f"{data[key]} {label}" for key, label in
             (("skippedTests", "skipped"), ("expectedFailures", "expected failures")) if data[key]]
    if data.get("runtimeWarnings"):
        notes.append(f"{len(items(data['runtimeWarnings']))} runtime warnings")
    if retried:
        notes.append("Passed only after a failed repetition: " + ", ".join(sorted(retried)[:3]))
    if notes:
        report["notes"] = notes
    listed = items(data.get("testFailures"))
    if listed:
        first = listed[0]
        name = f"{first.get('targetName')}/{first.get('testIdentifierString')}"
        match = next((f for f in failures if f["test"] == name), {})
        failure = {**match, "test": name, "message": clip(str(first.get("failureText", "")))}
        identifier = first.get("testIdentifierURL") or first.get("testIdentifierString")
        if isinstance(identifier, str) and identifier and not identifier.startswith("-"):
            failure["attachment_test_id"] = identifier
        failures.insert(0, failure)
    return report, results, failures


def source_label(source):
    """Translate Xcode's zero-based file URL fragment to editor coordinates."""
    location, _, fragment = str(source).partition("#")
    name = location.rsplit("/", 1)[-1]
    if not location.startswith("file:"):
        return clip(name)
    name = unquote(name)
    fields = parse_qs(fragment)
    for key in ("StartingLineNumber", "StartingColumnNumber"):
        value = fields.get(key, [""])[0]
        if not value.isdecimal() or len(value) > 10:
            break
        name += f":{int(value) + 1}"
    return clip(name)


def summarize(tool, copy, compact=False):
    report, _, failures = read_bundle(tool, copy)
    counts = report["counts"]
    if not counts["totalTestCount"]:
        # A cancelled test action can precede the underlying compiler error.
        build = tool.query(BUILD, copy)
        errors = items(build.get("errors"))
        report["build"] = {"status": build.get("status"), "errors": len(errors)}
        if errors:
            issue = next((error for error in errors if error.get("sourceURL")), errors[0])
            report["first_failure"] = {"message": clip(str(issue.get("message", "")))}
            if issue.get("sourceURL"):
                report["first_failure"]["source"] = issue["sourceURL"]
            if compact:
                failure = report["first_failure"]
                if issue.get("issueType"):
                    failure["type"] = clip(str(issue["issueType"]))
                related, other = [], []
                for error in errors:
                    if error is issue:
                        continue
                    if (error.get("sourceURL") and error.get("message") == issue.get("message")
                            and error.get("issueType") == issue.get("issueType")):
                        related.append(source_label(error["sourceURL"]))
                    else:
                        item = {"message": clip(str(error.get("message", "")))}
                        if error.get("issueType"):
                            item["type"] = clip(str(error["issueType"]))
                        if error.get("sourceURL"):
                            item["source"] = source_label(error["sourceURL"])
                        other.append(item)
                bounded({"also_at": related}, "also_at", failure)
                bounded({"other_errors": other}, "other_errors", report["build"])
            return {"status": "failed", **report}, 1
        return {"status": "inconclusive", "diagnostic": "No tests ran", **report}, 3
    if counts["failedTests"] or report["result"] == "Failed":
        if failures:
            report["first_failure"] = failures[0]
        return {"status": "failed", **report}, 1
    if (report["result"] == "Passed" and counts["passedTests"] == counts["totalTestCount"]
            and not report.get("notes")):
        return {"status": "passed", **report}, 0
    return {"status": "inconclusive", **report}, 3


def read_metrics(data):
    found = {}
    for test in items(data):
        for sample in items(test.get("testRuns")):
            device = (sample.get("device") or {}).get("deviceId")
            config = (sample.get("testPlanConfiguration") or {}).get("configurationName")
            for metric in items(sample.get("metrics")):
                values = metric.get("measurements")
                if not isinstance(values, list) or not values or any(
                        type(v) not in (int, float) or not math.isfinite(v) for v in values):
                    raise Inconclusive("A performance metric has no valid measurements")
                key = (test.get("testIdentifierURL") or test.get("testIdentifier"),
                       metric.get("identifier") or metric.get("displayName"),
                       metric.get("unitOfMeasurement"), config, device)
                entry = found.setdefault(key, {"test": test.get("testIdentifier"),
                                               "metric": metric.get("displayName"), "unit": key[2],
                                               "configuration": config, "values": []})
                entry["values"] += values
                if "polarity" in metric:
                    entry["polarity"] = metric["polarity"]
    return found


def shorten(result, key, values):
    result[key] = values[:LIST_LIMIT]
    if len(values) > LIST_LIMIT:
        result[key + "_omitted"] = len(values) - LIST_LIMIT


def compare(tool, copy, baseline):
    (old, old_tests, _), (new, new_tests, _) = read_bundle(tool, baseline), read_bundle(tool, copy)
    if not old_tests or not new_tests:
        raise Inconclusive("Both bundles need executed tests")
    old_failed = {name for name, states in old_tests.items() if "Failed" in states}
    new_failed = {name for name, states in new_tests.items() if "Failed" in states}
    passed = {name for name, states in new_tests.items() if states == {"Passed"}}
    result = {"status": "compared", "baseline": old, "current": new}
    shorten(result, "new_failures", sorted(new_failed - old_failed))
    shorten(result, "fixed", sorted(old_failed & passed))
    # A test that was skipped or never ran has not been fixed.
    shorten(result, "unverified_fixes", sorted(old_failed - new_failed - passed))
    shorten(result, "only_in_baseline", sorted(old_tests.keys() - new_tests.keys()))
    shorten(result, "only_in_current", sorted(new_tests.keys() - old_tests.keys()))
    notes = []
    if sorted(map(str, old["environments"])) != sorted(map(str, new["environments"])):
        notes.append("Environments differ. Do not attribute metric changes to code.")
    try:
        tool.require(METRICS)
    except Inconclusive as error:
        notes.append(str(error))
        before = after = {}
    else:
        before = read_metrics(tool.query(METRICS, baseline, list))
        after = read_metrics(tool.query(METRICS, copy, list))
    changes = []
    for key in sorted(before.keys() & after.keys(), key=str):
        entry = dict(after[key])
        values, reference = entry.pop("values"), before[key]["values"]
        entry["samples"] = [len(reference), len(values)]
        entry["means"] = [math.fsum(reference) / len(reference), math.fsum(values) / len(values)]
        if entry["means"][0]:
            entry["change_percent"] = round((entry["means"][1] / entry["means"][0] - 1) * 100, 2)
        changes.append(entry)
    shorten(result, "metrics", changes)
    unmatched = len(before.keys() ^ after.keys())
    if unmatched:
        notes.append(f"{unmatched} metrics lack a match for test, unit, configuration and device")
    if notes:
        result["notes"] = notes
    return result, 0


def is_image(path):
    with path.open("rb") as file:
        head = file.read(12)
    return (head.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))
            or head[4:8] == b"ftyp" and head[8:12] in (b"heic", b"heix", b"mif1"))


def verify_export(directory):
    """Match the manifest against regular files. Names come from untrusted test data."""
    manifest = directory / "manifest.json"
    try:
        if manifest.is_symlink() or manifest.stat().st_size > JSON_LIMIT:
            raise ValueError
        data = json.loads(manifest.read_bytes())
        if not isinstance(data, list):
            raise ValueError
        entries = [(test["testIdentifier"], item) for test in data for item in test["attachments"]]
        names = [item["exportedFileName"] for _, item in entries]
        if any(not isinstance(name, str) or not name or name in (".", "..", "manifest.json")
               or set(name) & set("/\\\0") for name in names):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise Inconclusive("Missing or invalid attachment manifest. Removed the new output.") from None
    if len(set(names)) != len(names):
        raise Inconclusive("The manifest repeats a file name. Removed the new output.")
    present = {path.name for path in directory.iterdir() if path.is_file() and not path.is_symlink()}
    actual = {path.name for path in directory.iterdir()} - {"manifest.json"}
    if set(names) - present or actual - set(names):
        raise Inconclusive("Exported files do not match the manifest. Removed the new output.")
    files = []
    for test, item in entries:
        path = directory / item["exportedFileName"]
        files.append({"path": str(path), "test": test, "bytes": path.stat().st_size,
                      "image": is_image(path), "failure": item.get("isAssociatedWithFailure")})
    return files


def attachments(tool, copy, args, source):
    options = []
    summary = None
    if args.first_failure:
        summary, _ = summarize(tool, copy)
        identifier = summary.get("first_failure", {}).get("attachment_test_id")
        if not identifier:
            raise Inconclusive("No failed test with an export identifier. Check the summary.")
        options += ["--test-id", identifier]
    elif args.test_id:
        options += ["--test-id", args.test_id]
    if args.only_failures:
        options += ["--only-failures"]
    if args.filter:
        options += ["--filter", args.filter]
    tool.require(EXPORT, "--output-path", *[o for o in options if o.startswith("--")])
    if args.output:
        root = Path(args.output)
        root = root.parent.resolve() / root.name
        if root.is_relative_to(source):
            raise Inconclusive("Choose an output directory outside the bundle")
        try:
            root.mkdir(mode=0o700)
        except OSError as error:
            raise Inconclusive(f"The output needs a new directory: {root}: {error.strerror}") from None
    else:
        root = Path(tempfile.mkdtemp(prefix="xcresult-attachments-")).resolve()
    directory = root / "attachments"
    try:
        tool.call(*EXPORT, "--path", str(copy), "--output-path", str(directory), *options)
        files = verify_export(directory)
        if not files:
            raise Inconclusive("No attachments matched. Removed the new output.")
    except BaseException:
        # Remove only the directory created above, never a preexisting path.
        shutil.rmtree(root, ignore_errors=True)
        raise
    result = {"status": "exported", "output": str(root), "manifest": str(directory / "manifest.json"),
              "files": len(files), "images": sum(file["image"] for file in files)}
    if args.brief:
        selection = {"first_failure": args.first_failure, "test_id": args.test_id,
                     "only_failures": args.only_failures, "filter": args.filter}
        result["selection"] = {key: value for key, value in selection.items() if value}
    if summary:
        result["summary"] = summary
    # Failure-associated attachments first, since the listing can be truncated.
    shorten(result, "attachments", sorted(files, key=lambda file: not file["failure"]))
    return result, 0


def positive(value):
    number = float(value)
    if not 0 < number <= 86400:
        raise argparse.ArgumentTypeError("expected seconds between 0 and 86400")
    return number


def process(value):
    number = int(value)
    if number <= 1:
        raise argparse.ArgumentTypeError("expected the PID of the test runner")
    return number


def literal(value):
    if not value.strip() or value.startswith("-"):
        raise argparse.ArgumentTypeError("expected a nonempty value, not an option")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("summary", "Report counts and the first failure."),
                       ("compare", "Compare tests and metrics with a baseline."),
                       ("attachments", "Export and verify attachments in a new directory.")):
        command = commands.add_parser(name, help=text, description=text, allow_abbrev=False)
        command.add_argument("bundle", type=literal, help="Exact path to the .xcresult")
        ready = command.add_mutually_exclusive_group(required=True)
        ready.add_argument("--owner-pid", type=process, action="append",
                           help="Wait for this runner to exit first (repeatable)")
        ready.add_argument("--finished", action="store_true",
                           help="Confirm that the runner has already exited")
        command.add_argument("--owner-timeout", type=positive, default=600, metavar="SECONDS")
        command.add_argument("--timeout", type=positive, default=120, metavar="SECONDS",
                             help="Limit for the copy and each query")
        command.add_argument("--brief", action="store_true",
                             help="Single-line JSON with bounded lists and export location")
        if name == "compare":
            command.add_argument("--baseline", required=True, type=literal,
                                 help="Exact path to the earlier .xcresult")
        if name == "attachments":
            command.add_argument("--output", type=literal, help="New directory (default: private temporary)")
            selection = command.add_mutually_exclusive_group()
            selection.add_argument("--test-id", type=literal)
            selection.add_argument("--first-failure", action="store_true",
                                   help="Include the summary and export the first failed test's attachments")
            command.add_argument("--filter", type=literal, help="File name glob such as '*.png'")
            command.add_argument("--only-failures", action="store_true")
    return parser.parse_args(argv)


def inspect(args):
    for pid in args.owner_pid or ():
        wait_for_exit(pid, args.owner_timeout)
    source = bundle_path(args.bundle)
    baseline = bundle_path(args.baseline) if args.command == "compare" else None
    if source == baseline:
        raise Inconclusive("Compare two different bundles")
    tool = Tool(args.timeout)
    version = None if args.brief else tool.version
    with tempfile.TemporaryDirectory(prefix="xcresult-inspect-") as scratch:
        scratch = Path(scratch)
        copy = private_copy(source, scratch, args.timeout)
        if args.command == "summary":
            result, code = summarize(tool, copy, compact=args.brief)
        elif args.command == "compare":
            (scratch / "baseline").mkdir()
            result, code = compare(tool, copy, private_copy(baseline, scratch / "baseline", args.timeout))
            result["baseline_bundle"] = str(baseline)
        else:
            result, code = attachments(tool, copy, args, source)
    if args.brief:
        return brief(result), code
    return {**result, "bundle": str(source), "tool": version}, code


def bounded(source, key, target, convert=lambda value: value):
    values = source.get(key) or []
    omitted = source.get(key + "_omitted", 0) + max(0, len(values) - BRIEF_LIMIT)
    if values:
        target[key] = [convert(value) for value in values[:BRIEF_LIMIT]]
    if omitted:
        target[key + "_omitted"] = omitted


def brief(result):
    """Keep decisions, counts, caveats and locations. Drop devices, tool and repeated paths."""
    out = {key: result[key] for key in ("status", "diagnostic", "result", "counts", "first_failure",
                                        "build", "notes", "files", "images", "selection") if key in result}
    failure = out.get("first_failure")
    if failure and failure.get("source"):
        out["first_failure"] = dict(failure, source=source_label(failure["source"]))
    if result.get("environments"):
        out["environments"] = len(result["environments"])
    for key in ("baseline", "current", "summary"):
        if key in result:
            out[key] = brief(result[key])
    for key in ("new_failures", "fixed", "unverified_fixes", "only_in_baseline", "only_in_current"):
        bounded(result, key, out)
    bounded(result, "metrics", out, lambda entry: {
        key: entry[key] for key in ("test", "metric", "unit", "samples", "means", "change_percent")
        if key in entry})
    if "attachments" in result:
        out["output"] = result["output"]
        bounded(result, "attachments", out, lambda file: {
            "name": Path(file["path"]).relative_to(result["output"]).as_posix(),
            "test": file["test"], "bytes": file["bytes"],
            "image": file["image"], "failure": file["failure"]})
    return out


def main(argv):
    args = parse_args(argv)
    try:
        result, code = inspect(args)
    except Inconclusive as error:
        result, code = {"status": "inconclusive", "diagnostic": str(error)}, 3
    if args.brief:
        print(json.dumps(result, separators=(",", ":")))
    else:
        print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
