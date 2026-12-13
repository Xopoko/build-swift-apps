from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HELPER = Path(__file__).resolve().parents[2] / "shared/build_summary.py"


class BuildSummaryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="swift tests ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def invoke(self, *command, expected=0):
        tmp = str(self.root)
        run = subprocess.run(
            [sys.executable, str(HELPER), "--", *command],
            cwd=self.root, capture_output=True,
            env=dict(os.environ, TMPDIR=tmp, TEMP=tmp, TMP=tmp),
        )
        self.assertEqual(run.returncode, expected, run.stderr)
        self.assertLess(len(run.stdout), 5000)
        report = json.loads(run.stdout)
        self.assertEqual(report["exit"], expected)
        log = Path(report["log"])
        self.assertEqual(log.resolve().parent, self.root)
        if os.name == "posix":
            self.assertEqual(log.stat().st_mode & 0o077, 0)
        return report

    def output(self, lines, *args, expected=0):
        code = f"import os; os.write(1, {lines.encode()!r}); raise SystemExit({expected})"
        return self.invoke(sys.executable, "-c", code, *args, expected=expected)

    def test_xcode_failure_keeps_stderr_counts_bundle_and_original_exit(self):
        report = self.invoke(sys.executable, "-c", r"""
import os
os.write(1, b'Executed 1 test, with 1 failure (0 unexpected)\n')
os.write(2, b'\x1b[31mSample.swift:9: error: XCTAssertEqual failed\x1b[0m\n')
os.write(1, b'Executed 2 tests, with 1 failure (0 unexpected)\n' * 3)
os.write(2, b'Test broken() recorded an issue at Sample.swift:12\n')
os.write(1, b'Test run with 2 tests in 0 suites failed after 0.1 seconds with 1 issue.\n')
os.write(1, b'  /tmp/Tiny App.xcresult\n** TEST FAILED **\n')
raise SystemExit(65)
""", expected=65)
        self.assertEqual(report["status"], "failed")
        self.assertIn("2 tests, with 1 failure", report["last_xctest"])
        self.assertIn("1 issue", report["last_swift_testing"])
        self.assertEqual(report["result_bundle_hint"], "/tmp/Tiny App.xcresult")
        self.assertEqual(report["diagnostics"][0], "Sample.swift:9: error: XCTAssertEqual failed")
        self.assertIn("recorded an issue", report["diagnostics"][1])
        self.assertIn(b"\x1b[31mSample.swift", Path(report["log"]).read_bytes())

    def test_zero_exit_with_incomplete_or_conflicting_evidence(self):
        for lines in (
            "", "unexpected output", "Build complete!",
            "Build complete!\nwarning: No matching test cases were run",
            "Executed 0 tests, with 0 failures\n** TEST SUCCEEDED **",
            "Executed 3 tests, with 1 failure\n** TEST SUCCEEDED **",
            "Test run with 1 test failed after 0.1 seconds with 1 issue.",
            "error: build failed\nTest run with 1 test passed after 0.1 seconds.",
        ):
            with self.subTest(lines=lines):
                self.assertEqual(self.output(lines, "test")["status"], "unknown")

    def test_build_and_test_markers_are_distinct(self):
        self.assertEqual(self.output("Build complete! (0.1s)")["status"], "build-complete")
        self.assertEqual(self.output("** BUILD SUCCEEDED **")["status"], "build-complete")
        lines = ("Executed 0 tests, with 0 failures\n"
                 "\u2714 Test run with 1 test in 0 suites passed after 0.001 seconds.\n")
        report = self.output(lines, "test")
        self.assertEqual(report["status"], "tests-complete")
        self.assertIn("1 test", report["last_swift_testing"])
        self.assertEqual(self.output(lines, expected=1)["status"], "failed")

    def test_mixed_xctest_and_swift_testing_notices_are_visible(self):
        lines = ("Executed 1 test, with 0 failures\n"
                 "\u26a0\ufe0e Test bridge() recorded a warning at Legacy.swift:4:1: Issue recorded\n"
                 "\u2714 Test run with 1 test in 1 suite passed after 0.001 seconds with 2 warnings.")
        report = self.output(lines, "test")
        self.assertEqual(report["status"], "unknown")
        self.assertIn("recorded a warning", report["test_notice"])
        self.assertIn("2 warnings", report["last_swift_testing"])
        self.assertIn("0 failures", report["last_xctest"])

    def test_untrusted_output_is_bounded_and_full_bytes_survive(self):
        report = self.invoke(sys.executable, "-c", r"""
import os
os.write(1, b'x' * 300000 + b'\n')
for n in range(500):
    os.write(2, b'error: ' + str(n).encode() + b'\xff' * 500 + b'\n')
os.write(2, b'end\n')
raise SystemExit(1)
""", expected=1)
        self.assertEqual(len(report["diagnostics"]), 6)
        raw = Path(report["log"]).read_bytes()
        self.assertTrue(raw.endswith(b"end\n"))
        self.assertEqual(raw.count(b"\xff"), 250000)

    def test_argument_boundaries_and_unique_logs(self):
        args = ["$(touch injected)", "foo bar", "; echo fake", "--flag"]
        report = self.invoke(sys.executable, "-c", "import json,sys; print(json.dumps(sys.argv[1:]))", *args)
        self.assertEqual(json.loads(Path(report["log"]).read_bytes()), args)
        self.assertFalse((self.root / "injected").exists())
        self.assertNotEqual(report["log"], self.output("another command")["log"])

    def test_missing_tool(self):
        report = self.invoke(str(self.root / "missing-tool"), expected=127)
        self.assertEqual(report["status"], "failed")
        self.assertIn("missing-tool", report["diagnostics"][0])

    def test_launch_error_without_filename_reports_tool_but_not_arguments(self):
        run_command = runpy.run_path(str(HELPER))["run_command"]
        log = BytesIO()
        error = FileNotFoundError(2, "The system cannot find the file specified")
        with patch.object(subprocess, "run", side_effect=error):
            code = run_command(["missing-tool", "private-argument"], log)
        self.assertEqual(code, 127)
        self.assertIn(b"missing-tool", log.getvalue())
        self.assertIn(str(error).encode(), log.getvalue())
        self.assertNotIn(b"private-argument", log.getvalue())

    @unittest.skipUnless(os.name == "posix", "POSIX signals")
    def test_signal_exit(self):
        report = self.invoke(sys.executable, "-c", "import os; os.kill(os.getpid(), 15)", expected=143)
        self.assertEqual(report["status"], "failed")


if __name__ == "__main__":
    unittest.main()
