"""Verify guarded transitions with an offline Swift package and real Apple tools."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


HELPER = Path(__file__).resolve().parents[2] / "shared/test_plan.py"


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swift"), "macOS Swift required")
class NativeTestPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        version = subprocess.run(["swift", "--version"], capture_output=True, text=True, timeout=15)
        if version.returncode:
            raise unittest.SkipTest("Active Swift toolchain required")
        match = re.search(r"Swift version (\d+)\.(\d+)", version.stdout + version.stderr, re.I)
        cls.swift = tuple(map(int, match.groups())) if match else (0, 0)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.package = self.root / "Sample"
        sources = self.package / "Sources/Sample"
        tests = self.package / "Tests/SampleTests"
        sources.mkdir(parents=True)
        tests.mkdir(parents=True)
        tools = "6.0" if self.swift >= (6, 0) else "5.9"
        (self.package / "Package.swift").write_text(f"""// swift-tools-version: {tools}
import PackageDescription
let package = Package(
    name: "Sample",
    products: [.library(name: "Sample", targets: ["Sample"])],
    targets: [
        .target(name: "Sample"),
        .testTarget(name: "SampleTests", dependencies: ["Sample"])
    ]
)
""", encoding="utf-8")
        (sources / "Answer.swift").write_text("public let answer = 42\n", encoding="utf-8")
        (tests / "LegacyTests.swift").write_text("""import Sample
import XCTest

final class LegacyTests: XCTestCase {
    func testOne() { XCTAssertEqual(answer, 42) }
    func testTwo() { XCTAssertGreaterThan(answer, 0) }
}

final class UnavailableTests: XCTestCase {
    func testUnavailable() throws { throw XCTSkip("Unavailable fixture") }
}
""", encoding="utf-8")

    def invoke(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, HELPER, *args], cwd=self.package, capture_output=True, text=True,
            env=dict(os.environ, TMPDIR=str(self.root) + "/"), timeout=90,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        path = Path(json.loads(result.stdout)["trace"])
        self.assertTrue(path.resolve().is_relative_to(self.root))
        trace = json.loads(path.read_text(encoding="utf-8"))
        steps, receipts = trace["steps"], trace["receipts"]
        self.assertEqual([r["id"] for r in receipts], [s["id"] for s in steps[:len(receipts)]])
        if expected == 0:
            self.assertEqual(len(receipts), len(steps))
            self.assertEqual(receipts[-1]["status"], "tests-complete")
        return steps, receipts

    def test_swiftpm_scope_and_inconclusive_filters(self):
        suite_filter = "LegacyTests"
        if self.swift >= (6, 0):
            suite_filter += "|ModernTests"
            (self.package / "Tests/SampleTests/Modern.swift").write_text("""import Testing

struct ModernTests {
    @Test(arguments: [1, 2]) func positive(value: Int) { #expect(value > 0) }
}

#if compiler(>=6.3)
@Test func interrupted() throws { try Test.cancel() }
#endif
""", encoding="utf-8")
        steps, receipts = self.invoke("swiftpm", "--focus", "testOne", "--suite", suite_filter)
        self.assertEqual(len(steps), 2)
        focused, suite = (Path(r["log"]).read_text(encoding="utf-8") for r in receipts)
        self.assertIn("testOne", focused)
        self.assertNotIn("testTwo", focused)
        self.assertIn("testTwo", suite)
        if self.swift >= (6, 0):
            self.assertIn("positive", suite)
            self.assertEqual(receipts[1]["last_counts"], {"xctest": 2, "swift_testing": 1})

        inconclusive = ["DefinitelyMissing", "testUnavailable"]
        if self.swift >= (6, 3):
            inconclusive.append("positive|interrupted")
        for focus in inconclusive:
            with self.subTest(focus=focus):
                steps, receipts = self.invoke(
                    "swiftpm", "--focus", focus, "--suite", "LegacyTests", expected=3,
                )
                self.assertEqual(len(steps), 2)
                self.assertEqual(len(receipts), 1)
                self.assertEqual(receipts[0]["exit"], 0)
                self.assertEqual(receipts[0]["status"], "unknown")

    def test_xcode_split_build_test_and_result_bundle(self):
        if not shutil.which("xcodebuild") or not shutil.which("xcrun"):
            self.skipTest("Xcode required")
        for kind in ("summary", "tests"):
            if subprocess.run(["xcrun", "xcresulttool", "help", "get", "test-results", kind],
                              capture_output=True, timeout=15).returncode:
                self.skipTest(f"xcresulttool get test-results {kind} required")
        selected = ["--only", "SampleTests/LegacyTests/testOne"]
        if self.swift >= (6, 0):
            (self.package / "Tests/SampleTests/Modern.swift").write_text("""import Testing

struct Checks {
    @Test("Boundary", arguments: [1, 2]) func lower(value: Int) { #expect(value > 0) }
}
""", encoding="utf-8")
            method = "SampleTests/Checks/lower(value:)"
            selected += ["--only", method, "--expect-argument", method + "=2"]
        steps, receipts = self.invoke(
            "xcode", "--scheme", "Sample", "--destination", "platform=macOS",
            *selected, "--derived-data", str(self.root / "DD"),
            "--split-build",
        )
        self.assertEqual(len(steps), 4)
        self.assertIn("build-for-testing", steps[0]["argv"])
        self.assertIn("test-without-building", steps[1]["argv"])
        self.assertIn("xcresulttool", steps[2]["argv"])
        expected = selected.count("--only")
        self.assertEqual(receipts[-1]["verified"], expected)
        summary = json.loads(Path(receipts[2]["log"]).read_text(encoding="utf-8"))
        self.assertEqual(summary["passedTests"], expected)
        self.assertEqual(summary["failedTests"], 0)
        # Inspect the same completed bundle as a custom runner would.
        bundle = steps[2]["argv"][-1]
        read = subprocess.run(
            [sys.executable, "-B", HELPER.with_name("xcresult_inspect.py"), "summary", bundle, "--finished"],
            cwd=self.package, capture_output=True, text=True, timeout=90,
            env=dict(os.environ, TMPDIR=str(self.root) + "/"),
        )
        self.assertEqual(read.returncode, 0, read.stdout + read.stderr)
        self.assertEqual(json.loads(read.stdout)["counts"]["passedTests"], expected)
