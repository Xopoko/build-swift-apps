"""Check result bundle inspection with synthetic bundles and a stubbed xcresulttool."""

import contextlib
import io
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SHARED = Path(__file__).resolve().parents[2] / "shared"
with patch.object(sys, "path", [str(SHARED), *sys.path]):
    import xcresult_inspect as inspect

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 8
DEVICE = dict(deviceId="PRIVATE-ID", deviceName="Private Name", platform="macOS", osVersion="27.2",
              architecture="arm64", modelName="Mac")
CONFIG = dict(configurationId="1", configurationName="Default")


def case(name, result="Passed", *children):
    return dict(nodeType="Test Case", name="Display title", nodeIdentifier=name, result=result,
                children=list(children))


def run_of(*cases, **changes):
    """Build matching summary and tests output for one macOS run."""
    states = [c["result"] for c in cases]
    summary = dict(result="Failed" if "Failed" in states else "Passed", totalTestCount=len(cases),
                   passedTests=states.count("Passed"), failedTests=states.count("Failed"),
                   skippedTests=states.count("Skipped"), expectedFailures=0, runtimeWarnings=[],
                   testFailures=[dict(testName="Title", targetName="ShopTests", failureText="Total is wrong",
                                      testIdentifierString=c["nodeIdentifier"])
                                 for c in cases if c["result"] == "Failed"],
                   devicesAndConfigurations=[dict(device=DEVICE, testPlanConfiguration=CONFIG)])
    summary.update(changes)
    tree = dict(testNodes=[dict(nodeType="Unit test bundle", name="ShopTests", children=list(cases))])
    return {"summary": summary, "tests": tree, "metrics": []}


def metric(*values, unit="s", device="PRIVATE-ID"):
    return [dict(testIdentifier="Cart/testSpeed()", testRuns=[dict(
        device=dict(deviceId=device, deviceName="Private Name"), testPlanConfiguration=CONFIG,
        metrics=[dict(displayName="Clock", identifier="clock", unitOfMeasurement=unit,
                      measurements=list(values))])])]


class InspectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="xcresult tests ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.scratch = self.root / "scratch"
        self.scratch.mkdir()
        self.calls = []
        self.unsupported = ()
        self.files = {}
        self.manifest = None

    def bundle(self, name, data):
        path = self.root / name
        path.mkdir()
        (path / "Info.plist").write_text("plist")
        (path / "data.json").write_text(json.dumps(data))
        return path

    def stub(self, argv, stdout, stderr, timeout):
        if argv[0] == "/bin/cp":
            return subprocess.run(argv, stdout=stdout, stderr=stderr, timeout=timeout).returncode
        self.assertEqual(argv[:2], ("xcrun", "xcresulttool"))
        args = list(argv[2:])
        self.calls.append(args)
        if args == ["version"]:
            stdout.write(b"xcresulttool version 1")
        elif args[0] == "help":
            command = args[1:-1] if args[-1] in self.unsupported else args[1:]
            options = " --path --output-path --test-id --filter --only-failures"
            stdout.write(("OVERVIEW: x\n\nUSAGE: xcresulttool " + " ".join(command) + options).encode())
        else:
            copy = Path(args[args.index("--path") + 1])
            self.assertTrue(copy.is_relative_to(self.scratch), copy)
            data = json.loads((copy / "data.json").read_text())
            # Real queries may cache beside the data. That must not reach the input.
            (copy / "cache.sqlite3").write_text("cache")
            if args[0] == "export":
                output = Path(args[args.index("--output-path") + 1])
                self.assertFalse(output.exists())
                output.mkdir()
                for name, content in self.files.items():
                    (output / name).write_bytes(content)
                if self.manifest is not None:
                    (output / "manifest.json").write_text(json.dumps(self.manifest))
            elif (args[1] if args[1] == "build-results" else args[2]) in data:
                stdout.write(json.dumps(data[args[1] if args[1] == "build-results" else args[2]]).encode())
            else:
                stderr.write(b"Error: no data\nPRIVATE detail")
                return 64
        return 0

    def invoke(self, *args, expected=0, ready=("--finished",)):
        output = io.StringIO()
        with patch.object(inspect, "run", side_effect=self.stub), \
                patch.object(tempfile, "tempdir", str(self.scratch)), contextlib.redirect_stdout(output):
            code = inspect.main([*map(str, args), *ready])
        self.assertEqual(code, expected, output.getvalue())
        self.assertNotIn("PRIVATE", output.getvalue())
        self.assertNotIn("Private Name", output.getvalue())
        self.assertFalse(list(self.scratch.glob("xcresult-inspect-*")))
        return json.loads(output.getvalue())

    def test_summary_reports_first_failure_without_touching_input(self):
        message = dict(nodeType="Failure Message", name="Cart.swift:7: Total is wrong",
                       sourceLocation=dict(filePath="/src/Cart.swift", lineNumber=7))
        path = self.bundle("Failed Run.xcresult", run_of(
            case("Cart/testOK()"), case("Cart/testTotal()", "Failed", message), case("Cart/testZ()", "Failed")))
        before = inspect.fingerprint(path)
        result = self.invoke("summary", path, expected=1)
        self.assertEqual(inspect.fingerprint(path), before)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["bundle"], str(path))
        self.assertEqual(result["first_failure"], {
            "test": "ShopTests/Cart/testTotal()", "message": "Total is wrong", "source": "/src/Cart.swift:7",
            "attachment_test_id": "Cart/testTotal()"})
        self.assertEqual(result["environments"][0]["osVersion"], "27.2")
        self.assertFalse([call for call in self.calls if "test" in call or "xcodebuild" in call])

    def test_only_a_clean_run_passes(self):
        path = self.bundle("Pass.xcresult", run_of(case("Cart/testOK()")))
        self.assertEqual(self.invoke("summary", path)["status"], "passed")
        retry = case("Cart/testOK()", "Passed", dict(nodeType="Repetition", name="1", result="Failed"),
                     dict(nodeType="Repetition", name="2", result="Passed"))
        runs = {"retry": run_of(retry), "skip": run_of(case("A/a()"), case("A/b()", "Skipped")),
                "warning": run_of(case("A/a()"), runtimeWarnings=[dict(issueType="x", message="y")]),
                "mismatch": run_of(case("A/a()"), totalTestCount=2)}
        for name, data in runs.items():
            with self.subTest(name):
                result = self.invoke("summary", self.bundle(name + ".xcresult", data), expected=3)
                self.assertEqual(result["status"], "inconclusive")

    def test_build_failure_without_tests(self):
        data = run_of()
        data["build-results"] = dict(status="failed", errors=[
            dict(message="Testing cancelled because the build failed."),
            dict(message="Cannot find 'x'", issueType="Error", sourceURL="file:///src/A.swift")])
        result = self.invoke("summary", self.bundle("Build.xcresult", data), expected=1)
        self.assertEqual(result["first_failure"]["message"], "Cannot find 'x'")
        self.assertEqual(result["first_failure"]["source"], "file:///src/A.swift")
        data["build-results"]["errors"] = []
        result = self.invoke("summary", self.bundle("Empty.xcresult", data), expected=3)
        self.assertEqual(result["diagnostic"], "No tests ran")

    def test_rejects_unready_paths_and_unsupported_tools(self):
        self.assertIn("Not an", self.invoke("summary", self.root / "Missing.xcresult", expected=3)["diagnostic"])
        partial = self.root / "Partial.xcresult"
        partial.mkdir()
        self.assertIn("Info.plist", self.invoke("summary", partial, expected=3)["diagnostic"])
        path = self.bundle("Run.xcresult", run_of(case("A/a()")))
        if os.name == "posix":
            link = self.root / "Link.xcresult"
            link.symlink_to(path)
            self.assertIn("Not an", self.invoke("summary", link, expected=3)["diagnostic"])
        if os.name == "posix":
            for name, target in (("Inner.xcresult", "data.json"), ("Outer.xcresult", str(self.root))):
                inner = self.bundle(name, run_of(case("A/a()")))
                (inner / "Data").mkdir()
                (inner / "Data" / "link").symlink_to(target)
                self.assertIn("symbolic link", self.invoke("summary", inner, expected=3)["diagnostic"])
                self.assertFalse([c for c in self.calls if "--path" in c])
        states = iter(({"a": 1}, {"a": 2}))
        with patch.object(inspect, "fingerprint", side_effect=lambda _: next(states)):
            self.assertIn("changed", self.invoke("summary", path, expected=3)["diagnostic"])
        self.unsupported = ("summary",)
        self.assertIn("lacks get test-results summary", self.invoke("summary", path, expected=3)["diagnostic"])
        self.unsupported = ()
        broken = self.bundle("Broken.xcresult", {})
        self.assertIn("exited 64", self.invoke("summary", broken, expected=3)["diagnostic"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.invoke("summary", path, ready=())

    def test_query_timeout_is_bounded(self):
        path = self.bundle("Run.xcresult", run_of(case("A/a()")))
        output = io.StringIO()
        with patch.object(inspect, "run", side_effect=subprocess.TimeoutExpired("xcrun", 5)), \
                contextlib.redirect_stdout(output):
            self.assertEqual(inspect.main(["summary", str(path), "--finished", "--timeout", "5"]), 3)
        self.assertIn("exceeded 5 seconds", output.getvalue())

    @unittest.skipUnless(hasattr(select, "kqueue"), "kqueue required")
    def test_waits_for_the_owner(self):
        path = self.bundle("Run.xcresult", run_of(case("A/a()")))
        owner = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        self.addCleanup(owner.wait)
        self.addCleanup(owner.stdin.close)
        ready = ("--owner-pid", str(owner.pid), "--owner-timeout", "0.05")
        self.assertIn("still running", self.invoke("summary", path, expected=3, ready=ready)["diagnostic"])
        self.assertEqual(self.calls, [])
        owner.communicate(b"\n")
        self.invoke("summary", path, ready=ready)

    def test_compare_failures_and_matched_metrics(self):
        flaky = case("A/flaky()", "Passed", dict(nodeType="Repetition", name="1", result="Failed"),
                     dict(nodeType="Repetition", name="2", result="Passed"))
        old = run_of(case("A/fixed()", "Failed"), case("A/gone()", "Failed"), case("A/new()"),
                     case("A/flaky()", "Failed"))
        new = run_of(case("A/fixed()"), case("A/new()", "Failed"), flaky)
        old["metrics"], new["metrics"] = metric(2, 4), metric(6)
        first, second = self.bundle("Old.xcresult", old), self.bundle("New.xcresult", new)
        result = self.invoke("compare", second, "--baseline", first)
        self.assertEqual(result["new_failures"], ["ShopTests/A/new()"])
        self.assertEqual(result["fixed"], ["ShopTests/A/fixed()"])
        self.assertEqual(result["unverified_fixes"], ["ShopTests/A/flaky()", "ShopTests/A/gone()"])
        self.assertEqual(result["metrics"][0]["means"], [3, 6])
        self.assertEqual(result["metrics"][0]["change_percent"], 100)
        self.assertIn("failed repetition", result["current"]["notes"][0])
        self.assertNotIn("notes", result)
        for index, change in enumerate((dict(unit="ms"), dict(device="PRIVATE-OTHER"))):
            new["metrics"] = metric(6, **change)
            other = self.bundle(f"Other{index}.xcresult", new)
            result = self.invoke("compare", other, "--baseline", first)
            self.assertEqual(result["metrics"], [])
            self.assertIn("2 metrics lack a match", result["notes"][0])
        self.invoke("compare", first, "--baseline", first, expected=3)
        self.unsupported = ("metrics",)
        result = self.invoke("compare", second, "--baseline", first)
        self.assertEqual((result["metrics"], result["fixed"]), ([], ["ShopTests/A/fixed()"]))
        self.assertIn("lacks get test-results metrics", result["notes"][0])

    def export(self, *names):
        self.manifest = [dict(testIdentifier="A/a()", attachments=[
            dict(exportedFileName=name, suggestedHumanReadableName="Shot", isAssociatedWithFailure=name == "b.png")
            for name in names])]

    def test_attachments_use_a_fresh_private_directory(self):
        path = self.bundle("Run.xcresult", run_of(case("A/a()", "Failed")))
        self.files = {"a.txt": b"log", "b.png": PNG}
        self.export("a.txt", "b.png")
        output = self.root / "shots"
        result = self.invoke("attachments", path, "--output", output, "--test-id", "A/a()", "--only-failures")
        self.assertEqual((result["files"], result["images"]), (2, 1))
        self.assertTrue(result["attachments"][0]["path"].endswith("b.png"))
        self.assertIn("--only-failures", self.calls[-1])
        self.assertTrue(Path(result["manifest"]).is_relative_to(output))
        if os.name == "posix":
            self.assertEqual(output.stat().st_mode & 0o077, 0)
        self.assertIn("new directory", self.invoke("attachments", path, "--output", output, expected=3)["diagnostic"])
        inside = self.invoke("attachments", path, "--output", path / "shots", expected=3)
        self.assertIn("outside the bundle", inside["diagnostic"])
        self.assertFalse((path / "shots").exists())

    def test_first_failure_exports_by_url_not_display_name(self):
        data = run_of(case("A/a()", "Failed"))
        url = "test://com.apple.xcode/Shop/ShopTests/A/a"
        data["summary"]["testFailures"][0]["testIdentifierURL"] = url
        failed = self.bundle("Failed.xcresult", data)
        self.files = {"note.txt": b"ordinary attachment"}
        self.export("note.txt")
        result = self.invoke("attachments", failed, "--first-failure", "--output", self.root / "notes")
        self.assertIn(url, self.calls[-1])
        self.assertNotIn("--only-failures", self.calls[-1])
        self.assertEqual(result["summary"]["counts"]["failedTests"], 1)
        passed = self.bundle("Passed.xcresult", run_of(case("A/a()")))
        self.invoke("attachments", passed, "--first-failure", expected=3)
        self.assertNotIn("export", self.calls[-1])

    def raw(self, *args, expected=0):
        output = io.StringIO()
        with patch.object(inspect, "run", side_effect=self.stub), \
                patch.object(tempfile, "tempdir", str(self.scratch)), contextlib.redirect_stdout(output):
            self.assertEqual(inspect.main([*map(str, args), "--finished", "--brief"]), expected)
        text = output.getvalue()
        self.assertEqual(text.count("\n"), 1)
        for private in ("PRIVATE", "Private Name", "27.2", "arm64", "xcresulttool version", "Run.xcresult"):
            self.assertNotIn(private, text)
        if args[0] != "attachments":
            self.assertNotIn(str(self.root), text)
        return json.loads(text)

    def test_brief_keeps_decisions_and_bounds_lists(self):
        retry = case("A/flaky()", "Passed", dict(nodeType="Repetition", name="1", result="Failed"))
        message = dict(nodeType="Failure Message", name="m", sourceLocation=dict(filePath="/src/Cart.swift", lineNumber=7))
        path = self.bundle("Run.xcresult", run_of(case("A/bad()", "Failed", message), retry))
        result = self.raw("summary", path, expected=1)
        self.assertEqual((result["status"], result["counts"]["failedTests"], result["environments"]), ("failed", 1, 1))
        self.assertEqual(result["first_failure"]["source"], "Cart.swift:7")
        self.assertIn("failed repetition", result["notes"][0])
        self.assertNotIn(["version"], self.calls)
        helps = [tuple(call) for call in self.calls if call[0] == "help"]
        self.assertEqual(len(helps), len(set(helps)))

        old = run_of(*[case(f"A/t{index}()") for index in range(12)], case("A/bad()", "Failed"))
        old["metrics"] = metric(2)
        new = run_of(case("A/bad()", "Skipped"))
        new["metrics"] = metric(3, unit="ms")
        first, second = self.bundle("Old.xcresult", old), self.bundle("New.xcresult", new)
        result = self.raw("compare", second, "--baseline", first)
        self.assertEqual((len(result["only_in_baseline"]), result["only_in_baseline_omitted"]), (10, 2))
        self.assertEqual(result["unverified_fixes"], ["ShopTests/A/bad()"])
        self.assertEqual(result["current"]["notes"], ["1 skipped"])
        self.assertIn("2 metrics lack a match", result["notes"][-1])
        self.assertEqual(self.raw("compare", first, "--baseline", first, expected=3)["status"], "inconclusive")

        self.files = {name: PNG for name in ("a.png", "b.png")}
        self.export("a.png", "b.png")
        result = self.raw("attachments", path, "--only-failures", "--filter", "*.png")
        self.assertEqual(result["selection"], {"only_failures": True, "filter": "*.png"})
        self.assertEqual([item["name"] for item in result["attachments"]],
                         ["attachments/b.png", "attachments/a.png"])
        directory = Path(result["output"]) / "attachments"
        self.assertEqual(sorted(p.name for p in directory.iterdir()), ["a.png", "b.png", "manifest.json"])
        self.assertEqual(Path(result["output"]).parent, self.scratch.resolve())

    def test_brief_groups_matching_source_diagnostics(self):
        data = run_of()
        errors = [dict(message="Cancelled")] + [
            dict(message="Bad expression", issueType="Swift Compiler Error",
                 sourceURL=f"file:///src/My%20Code.swift#StartingLineNumber={line}"
                 "&StartingColumnNumber=0&Timestamp=1234") for line in (0, 3)]
        errors.append(dict(message="Bad expression", issueType="Other", sourceURL="file:///src/B.swift"))
        data["build-results"] = dict(status="failed", errors=errors)
        report = self.raw("summary", self.bundle("Broken.xcresult", data), expected=1)
        self.assertEqual(report["first_failure"], {"message": "Bad expression", "source": "My Code.swift:1:1",
                                                   "type": "Swift Compiler Error",
                                                   "also_at": ["My Code.swift:4:1"]})
        self.assertEqual(report["build"]["other_errors"], [
            {"message": "Cancelled"}, {"message": "Bad expression", "type": "Other", "source": "B.swift"}])

    def test_attachment_failures_remove_only_new_output(self):
        path = self.bundle("Run.xcresult", run_of(case("A/a()")))
        self.files = {"a.png": PNG}
        keep = self.root / "keep"
        keep.mkdir()
        (keep / "note.txt").write_text("mine")
        cases = [("missing.png",), ("../a.png",), ("a.png", "a.png"), None, ()]
        for index, names in enumerate(cases):
            with self.subTest(names):
                if names is None:
                    self.manifest = None
                else:
                    self.export(*names)
                if not names:
                    self.files = {}
                output = self.root / f"out{index}"
                result = self.invoke("attachments", path, "--output", output, expected=3)
                self.assertFalse(output.exists())
                default = self.invoke("attachments", path, expected=3)
                self.assertEqual(default["diagnostic"], result["diagnostic"])
                self.assertFalse(list(self.scratch.glob("xcresult-attachments-*")))
        self.assertEqual(result["diagnostic"], "No attachments matched. Removed the new output.")
        self.assertIn("new directory", self.invoke("attachments", path, "--output", keep, expected=3)["diagnostic"])
        self.assertEqual((keep / "note.txt").read_text(), "mine")
        self.assertTrue(path.joinpath("data.json").is_file())

if __name__ == "__main__":
    unittest.main()
