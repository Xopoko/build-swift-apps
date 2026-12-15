"""Portable checks of the Swift test execution graph and its stop conditions."""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


SHARED = Path(__file__).resolve().parents[2] / "shared"
with patch.object(sys, "path", [str(SHARED), *sys.path]):
    import test_plan as flow

SWIFT = ["swiftpm", "--focus", "checkout", "--suite", "Cart Tests"]
XCODE = ["xcode", "--workspace", "Shop App.xcworkspace", "--scheme", "Shop",
         "--destination", "platform=macOS", "--only", "ShopTests/Cart/testTotal"]
PASS = ("Executed 0 tests, with 0 failures\n"
        "\u2714 Test checkout() passed after 0.02 seconds.\n"
        "\u2714 Test run with 1 test in 1 suite passed after 0.02 seconds.\n")
BUILD = "** TEST BUILD SUCCEEDED **"
TEST = "** TEST EXECUTE SUCCEEDED **"
COUNTS = dict(result="Passed", totalTestCount=1, passedTests=1, failedTests=0,
              skippedTests=0, expectedFailures=0)


def bundle(target, identifier, *labels):
    case = dict(nodeType="Test Case", name="Display title", nodeIdentifier=identifier,
                result="Passed", children=[dict(nodeType="Arguments", name=label, result="Passed")
                                           for label in labels])
    return dict(nodeType="Unit test bundle", name=target, children=[case])


class TestPlanTests(unittest.TestCase):
    def invoke(self, args, outputs, expected=0, make_bundle=True):
        temp = tempfile.TemporaryDirectory(prefix="swift tests ")
        self.addCleanup(temp.cleanup)
        directory = Path(temp.name).resolve()
        steps = flow.plan(flow.parse_args(args), directory)
        path = directory / "trace.json"
        calls = []

        def dispatch(argv, log):
            checkpoint = json.loads(path.read_text())
            self.assertEqual(len(checkpoint["receipts"]), len(calls))
            self.assertEqual(checkpoint["steps"][len(calls)]["argv"], list(argv))
            code, output = outputs[len(calls)]
            calls.append(argv)
            if make_bundle and "-resultBundlePath" in argv:
                Path(argv[argv.index("-resultBundlePath") + 1]).mkdir()
            log.write(output.encode())
            return code

        with patch.object(flow, "run_command", side_effect=dispatch):
            result, code = flow.execute(steps, directory)
        self.assertEqual(code, expected, result)
        self.assertEqual(len(calls), len(outputs))
        self.assertLess(len(json.dumps(result)), 5000)
        trace = json.loads(Path(result["trace"]).read_text())
        self.assertEqual(trace["cwd"], str(Path.cwd()))
        self.assertEqual(len(trace["receipts"]), len(calls))
        for receipt, (child, data) in zip(trace["receipts"], outputs):
            self.assertEqual(receipt["exit"], child)
            log = Path(receipt["log"])
            self.assertEqual(log.read_bytes(), data.encode())
            if os.name == "posix":
                self.assertEqual(log.stat().st_mode & 0o077, 0)
        return calls, result

    def test_exact_arguments_and_mixed_frameworks(self):
        inject = "$(touch surprise); suite"
        calls, result = self.invoke(SWIFT + ["--configuration", "release"],
                                    [(0, inject + "\n" + PASS), (0, PASS)])
        base = ("swift", "test", "--configuration", "release", "--filter")
        self.assertEqual(calls, [base + ("checkout",), base + ("Cart Tests",)])
        self.assertEqual(result["counts"]["focus"], {"swift_testing": 1, "xctest": 0})
        calls, _ = self.invoke(["swiftpm", "--focus", inject, "--all"], [(0, PASS), (0, PASS)])
        self.assertEqual(calls[0][-1], inject)
        self.assertEqual(calls[-1], ("swift", "test"))

    def test_incomplete_or_conflicting_evidence_does_not_expand_scope(self):
        for log in ("", "Build complete!", PASS.splitlines()[-1], PASS + "error: unexpected",
                    PASS.replace("1 test in", "2 tests in"),
                    PASS + "Test Suite 'Other' failed at 12:01.\n",
                    "Test Case 'testOne' passed (0.01 seconds).\nExecuted 2 tests, with 0 failures\n",
                    PASS + "warning: No matching test cases were run",
                    PASS + "\u200b\u279c Test one() skipped: unavailable",
                    PASS + "Executed 1 test, with 1 test skipped and 0 failures",
                    PASS + "Executed 1 test, with 0 failures",
                    PASS + "Test another() failed after 0.001 seconds.",
                    PASS + "Test run with 0 tests passed after 0.1 seconds.",
                    PASS + "Test run with 2 tests failed after 0.1 seconds."):
            with self.subTest(log=log):
                _, result = self.invoke(SWIFT, [(0, log)], 3)
                self.assertEqual((result["stopped_at"], result["status"]), ("focus", "unknown"))

    def test_swift_testing_can_cancel_or_warn_despite_a_passing_summary(self):
        cancelled = "\u279c Test second() was cancelled after 0.01 seconds.\n"
        _, result = self.invoke(SWIFT, [(0, cancelled + PASS.replace("1 test in", "2 tests in"))], 3)
        self.assertIn("cancelled", result["skip"])
        for notice in ("\u26a0\ufe0e Test bridge() recorded a warning at Suite.swift:5:1: An API was misused",
                       "\u2501 Test checkout() recorded a known issue at Order.swift:2:1",
                       "Test run with 1 test passed after 0.01 seconds with 2 warnings."):
            with self.subTest(notice=notice):
                _, result = self.invoke(SWIFT, [(0, PASS + notice)], 3)
                self.assertEqual(result["status"], "unknown")
                self.assertIn("Test ", result["diagnostic"])
        self.invoke(SWIFT, [(0, "Dependency.swift:4: warning: deprecated\n" + PASS), (0, PASS)])

    def test_swiftpm_multiple_products_preserve_earlier_matches_and_skip_nested_totals(self):
        xctest = ("Test Suite 'Selected tests' started at 12:00.\n"
                  "Test Case 'testOne' passed (0.01 seconds).\n"
                  "Executed 1 test, with 0 failures\n"
                  "Test Suite 'Selected tests' passed at 12:01.\n"
                  "Executed 1 test, with 0 failures\n"
                  "Test Suite 'Selected tests' started at 12:02.\n"
                  "Test Suite 'Selected tests' passed at 12:03.\n"
                  "Executed 0 tests, with 0 failures\n")
        modern = ("Test run started.\nTest other() passed after 0.01 seconds.\n"
                  "Test run with 1 test passed after 0.01 seconds.\n")
        _, result = self.invoke(SWIFT, [(0, xctest), (0, xctest + modern * 2)])
        self.assertEqual(result["counts"]["focus"], {"xctest": 1})
        self.assertEqual(result["counts"]["suite"], {"xctest": 1, "swift_testing": 2})
        for incomplete in ("Test run started.\n", "Test Suite 'All tests' started at 12:04.\n",
                           "Test run started.\nTest run with 1 test passed after 0.01 seconds.\n"):
            self.invoke(SWIFT, [(0, modern + incomplete)], 3)

    def test_nested_xctest_summary_cannot_complete_a_truncated_run(self):
        partial = ("Test Suite 'All tests' started at 12:00.\n"
                   "Test Case 'testOne' passed (0.01 seconds).\n"
                   "Test Suite 'FirstTests' passed at 12:01.\n"
                   "Executed 1 test, with 0 failures\n")
        for tail in ("Test Suite 'MoreTests' started at 12:02.\n",
                     "Test Suite 'All tests' passed at 12:02.\n",
                     "Test Suite 'All tests' failed at 12:02.\nExecuted 1 test, with 0 failures\n"):
            with self.subTest(tail=tail):
                _, result = self.invoke(SWIFT, [(0, partial + tail)], 3)
                self.assertEqual(result["stopped_at"], "focus")

    def test_child_failure_and_final_uncertainty(self):
        for steps, exit_code in (([(143, PASS)], 143), ([(0, PASS), (1, "error: failed")], 1),
                                 ([(0, PASS), (0, "")], 3)):
            _, result = self.invoke(SWIFT, steps, exit_code)
            self.assertEqual(result["stopped_at"], "focus" if len(steps) == 1 else "suite")

    def test_only_first_error_is_inlined(self):
        _, result = self.invoke(SWIFT, [(1, "error: first\nerror: second\n")], 1)
        self.assertEqual(result["diagnostic"], "error: first")
        self.assertNotIn("second", json.dumps(result))
        trace = json.loads(Path(result["trace"]).read_text())
        self.assertEqual(trace["receipts"][0]["diagnostics"], ["error: first", "error: second"])

    def test_guard_needs_immediate_successful_predecessor(self):
        step = flow.plan(flow.parse_args(SWIFT), Path.cwd())[1]
        valid = dict(id="focus", status="tests-complete", exit=0)
        self.assertTrue(flow.eligible(step, valid))
        for receipt in (None, {}, dict(valid, id="suite"), dict(valid, status="unknown"),
                        dict(valid, exit=1), dict(valid, exit=None)):
            self.assertFalse(flow.eligible(step, receipt))

    def test_xcode_frozen_build_settings_and_bundle(self):
        args = XCODE + ["--split-build", "--test-plan", "Smoke", "--derived-data", "Custom DD"]
        tree = {"testNodes": [bundle("ShopTests", "Cart/testTotal")]}
        calls, result = self.invoke(args, [(0, BUILD), (0, TEST), (0, json.dumps(COUNTS)), (0, json.dumps(tree))])
        build, test, read, selection = calls
        self.assertEqual(selection[-1], read[-1])
        self.assertEqual(result["verified_selectors"], 1)
        self.assertEqual(build[:-1], test[:-3])
        self.assertIn("Smoke", build)
        self.assertIn("-only-testing:ShopTests/Cart/testTotal", build)
        self.assertEqual(test[-2], read[-1])
        self.assertEqual(result["status"], "tests-complete")

    def test_partial_selection_cannot_hide_behind_a_green_summary(self):
        method = "ShopTests/Pricing/check(value:)"
        args = XCODE + ["--only", method, "--expect-argument", method + "=2"]
        first = bundle("ShopTests", "Cart/testTotal")
        second = bundle("ShopTests", "Pricing/check(value:)", "1", "2")
        reports = [(0, "** TEST SUCCEEDED **"), (0, json.dumps(dict(COUNTS, totalTestCount=2, passedTests=2)))]
        for other in (bundle("Elsewhere", "Pricing/check(value:)", "2"),
                      bundle("ShopTests", "Pricing/check(other:)", "2"),
                      bundle("ShopTests", "Pricing/check(value:)", "private label")):
            _, result = self.invoke(args, reports + [(0, json.dumps({"testNodes": [first, other]}))], 3)
            self.assertEqual(result["stopped_at"], "selection")
            self.assertNotIn("private label", json.dumps(result))
        tree = {"testNodes": [first, second]}
        calls, result = self.invoke(args, reports + [(0, json.dumps(tree))])
        self.assertEqual(result["verified_selectors"], 2)
        self.assertIn("-only-testing:" + method, calls[0])
        self.assertNotIn(method + "=2", calls[0])
        second["children"][0]["children"][1]["result"] = "Skipped"
        self.invoke(args, reports + [(0, json.dumps(tree))], 3)

    def test_scoped_selection_requires_unambiguous_execution_evidence(self):
        args = XCODE[:-1] + ["ShopTests/Cart"]
        reports = [(0, "** TEST SUCCEEDED **"), (0, json.dumps(COUNTS))]
        tree = {"testNodes": [bundle("ShopTests", "Cart/testTotal")]}
        self.invoke(args, reports + [(0, json.dumps(tree))])
        for invalid in (dict(tree, devices=[{}, {}]), {"testNodes": "invalid"},
                        {"testNodes": [dict(tree["testNodes"][0], result="Failed")]},
                        {"testNodes": [bundle("ShopTests", "CartExtra/testTotal")]}):
            self.invoke(args, reports + [(0, json.dumps(invalid))], 3)
        _, failed = self.invoke(args, reports + [(127, '{"name":"error: private label"')], 127)
        self.assertNotIn("private label", json.dumps(failed))
        calls, _ = self.invoke(XCODE[:-2] + ["--all"], reports)
        self.assertEqual(calls[-1][4], "summary")

    def test_xcode_wrong_action_missing_bundle_or_conflict_stops(self):
        args = XCODE + ["--split-build"]
        for log in ("** BUILD SUCCEEDED **", TEST, BUILD + "\nerror: unavailable"):
            self.invoke(args, [(0, log)], 3)
        self.invoke(args, [(0, BUILD), (0, "** TEST SUCCEEDED **")], 3)
        self.invoke(args, [(0, BUILD), (65, TEST)], 65)
        self.invoke(XCODE, [(0, "** TEST SUCCEEDED **")], 3, make_bundle=False)

    def test_xcode_requires_coherent_counts(self):
        for report in ("invalid", "{}", "[]", json.dumps(dict(COUNTS, passedTests=True)),
                       json.dumps(dict(COUNTS, passedTests=0, totalTestCount=0)),
                       json.dumps(dict(COUNTS, totalTestCount=2)), json.dumps(dict(COUNTS, skippedTests=1)),
                       json.dumps(dict(COUNTS, result="unknown"))):
            with self.subTest(report=report):
                self.invoke(XCODE, [(0, "** TEST SUCCEEDED **"), (0, report)], 3)
        self.invoke(XCODE, [(0, "** TEST SUCCEEDED **"), (0, json.dumps(dict(COUNTS, failedTests=1)))], 1)
        self.invoke(XCODE, [(0, "** TEST SUCCEEDED **"), (127, "error: missing tool")], 127)
        warning = dict(COUNTS, runtimeWarnings=[{"message": "private text"}])
        _, result = self.invoke(XCODE, [(0, "** TEST SUCCEEDED **"), (0, json.dumps(warning))], 3)
        self.assertIn("runtimeWarnings", result["diagnostic"])
        self.assertNotIn("private text", json.dumps(result))

    def test_unknown_scope_rejected_and_preview_never_runs(self):
        for args in (SWIFT[:-2], SWIFT + ["--all"], SWIFT[:-1] + ["checkout"],
                     SWIFT + ["--focus=another"], XCODE + ["--only", XCODE[-1]],
                     XCODE + ["--expect-argument", "OtherTests/run()=3"], XCODE + ["--only", "@list"],
                     XCODE[:-2], XCODE + ["--project", "Shop.xcodeproj"], XCODE[:-1] + ["  "]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                flow.parse_args(args)
        with patch.object(flow, "run_command") as launch, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(flow.main(XCODE + ["--dry-run"]), 0)
            launch.assert_not_called()
            self.assertEqual(len(json.loads(output.getvalue())), 3)
