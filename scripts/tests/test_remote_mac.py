"""No SSH connections. Use separate synthetic checkouts and a local Mac subprocess."""

import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "skills/remote-mac-runner/scripts/remote_mac.py"
remote = runpy.run_path(str(RUNNER))
BASE = ["--host", "build-mac", "--cwd", "~/Work [Dev]/Store App"]
FILE = "Sources [Demo]/Caf\u00e9's Price.swift"
OPTIONS = ["--check", FILE, "--absent", "Old.swift"]
PLAN = ["--plan", "--", "swiftpm", "--focus", "testPrice", "--suite", "StoreTests"]
BUILD = ["--", "xcodebuild", "-scheme", "Store App", "build"]
REAL_RUN = subprocess.run


class RemoteMacTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.client = self.root / "client"
        self.mac = self.root / "Work [Dev]/Store App"
        for folder in (self.client, self.mac):
            (folder / FILE).parent.mkdir(parents=True)
            (folder / FILE).write_bytes(b"// private project text\n")
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.client)
        self.addCleanup(setattr, sys, "path", sys.path.copy())

    def invoke(self, args, expected=0, transport=None):
        output = io.StringIO()
        with patch.object(subprocess, "run", side_effect=transport) as ssh, contextlib.redirect_stdout(output):
            code = remote["main"](BASE + args)
            self.assertEqual(ssh.call_count, int(transport is not None))
        self.assertEqual(code, expected, output.getvalue())
        return json.loads(output.getvalue())

    def test_preview_stays_local_and_preserves_input(self):
        report = self.invoke(["--dry-run", *OPTIONS, *PLAN])
        self.assertEqual(report["status"], "preview")
        self.assertEqual(report["args"], PLAN[2:])
        self.assertEqual(report["files"], [FILE])
        self.assertEqual(report["absent"], ["Old.swift"])

    @unittest.skipUnless(shutil.which("pwsh"), "optional PowerShell client")
    def test_powershell_preview_preserves_splatted_paths_and_plan_scope(self):
        script = """
$target = @('--host', 'build-mac', '--cwd', '~/Work [Dev]/Store App')
$inputs = @('--check', $env:CHECK_FILE, '--absent', 'Old.swift')
& $env:PYTHON_EXE -B $env:RUNNER @target @inputs --dry-run --plan -- xcode --workspace 'Store App.xcworkspace' --scheme 'Store App' --destination 'platform=macOS' --only 'StoreTests/CartTests/testTotal'
exit $LASTEXITCODE
"""
        output = subprocess.check_output(
            ["pwsh", "-NoProfile", "-NonInteractive", "-Command", script], timeout=30,
            env=dict(os.environ, PYTHON_EXE=sys.executable, RUNNER=str(RUNNER), CHECK_FILE=FILE,
                     POWERSHELL_TELEMETRY_OPTOUT="1", POWERSHELL_UPDATECHECK="Off"))
        report = json.loads(output)
        self.assertEqual(report["status"], "preview")
        self.assertEqual(report["cwd"], BASE[-1])
        self.assertEqual(report["files"], [FILE])
        self.assertEqual(report["args"], ["xcode", "--workspace", "Store App.xcworkspace",
                                          "--scheme", "Store App", "--destination", "platform=macOS",
                                          "--only", "StoreTests/CartTests/testTotal"])

    def test_invalid_inputs_never_connect(self):
        for args in (
            ["--host=-oProxyCommand=bad", "--cwd", "/tmp"],
            ["--host", "other host", "--cwd", "/tmp"],
            ["--host", "demo", "--cwd", "C:\\work"],
            BASE + ["--host=another"], BASE + ["--cwd", "/other"],
            BASE + ["--developer-dir", "relative"], BASE + ["--"],
            BASE + ["--check", "../outside"], BASE + ["--absent", "/no"],
            BASE + ["--absent", "C:outside"], BASE + ["--check", "missing"],
            BASE + OPTIONS + ["--check", "./" + FILE], BASE + ["--absent", FILE],
            BASE + ["--check", "Sources [Demo]"], BASE + PLAN[:-2], BASE + PLAN + ["--dry-run"],
        ):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), \
                    patch.object(subprocess, "run") as ssh, self.assertRaises(SystemExit) as error:
                remote["main"](args)
            self.assertEqual(error.exception.code, 2)
            ssh.assert_not_called()

    def test_only_selected_digests_and_literal_argv_cross_the_boundary(self):
        args = ["swift", "test", "--filter", "A's [1] / \u4e2d $(touch sentinel) $var; echo text"]
        def transport(cmd, input, stdout):
            self.assertEqual(cmd[0], "ssh")
            self.assertEqual(cmd[-3:], ["--", "build-mac", remote["BOOTSTRAP"]])
            self.assertIn("StrictHostKeyChecking=yes", cmd)
            self.assertIn("BatchMode=yes", cmd)
            self.assertNotIn(b"private project text", input)
            request = json.loads(input)
            self.assertEqual(set(request["modules"]), {"build_summary.py", "test_plan.py", "remote_mac.py"})
            job = request["job"]
            self.assertEqual(job["args"], args)
            self.assertEqual(job["cwd"], BASE[-1])
            self.assertEqual(len(job["files"][FILE]), 64)
            self.assertIsNone(job["files"]["Old.swift"])
            return subprocess.CompletedProcess(cmd, 0, json.dumps(
                dict(status="tests-complete", checked=2, cwd="/demo", exit=0, log="/tmp/job.log")))
        self.invoke(OPTIONS + ["--"] + args, transport=transport)

    def test_reject_incomplete_or_contradictory_responses_without_retry(self):
        for args, code, output in (
            ([], 0, b'{"status":"ready"}'),
            ([], 255, b'{"status":"ready","checked":2,"cwd":"/demo"}'),
            (BUILD, 0, b'{"status":"build-complete","exit":0}'),
            (BUILD, 0, b'{"status":"build-complete","exit":65,"log":"/log","checked":2,"cwd":"/demo"}'),
            (BUILD, 0, b'{"status":"build-complete","exit":0,"log":"/log","checked":0,"cwd":"/demo"}'),
            (BUILD, 0, b"extra login output\n{}"), (BUILD, 0, b'{"status":'),
            (PLAN, 0, b'{"status":"build-complete","exit":0,"trace":"/result","checked":2,"cwd":"/demo"}'),
        ):
            with self.subTest(args=args, output=output):
                report = self.invoke(OPTIONS + args, 255,
                                     lambda *a, **k: subprocess.CompletedProcess([], code, output))
                self.assertEqual(report["status"], "transport-error")
        self.invoke(BUILD, 255, FileNotFoundError())

    @unittest.skipUnless(os.name == "posix", "POSIX symlink fixture")
    def test_symlinks_are_not_inputs(self):
        (self.client / "link").symlink_to(self.mac, target_is_directory=True)
        for name in ("link/" + FILE, "link/missing"):
            with self.assertRaises(ValueError):
                remote["fingerprint"](name)

    def local_transport(self, cmd, input, stdout):
        # Exercise the actual command, remote shell and JSON payload, without ssh.
        temp = str(self.root) + "/"
        return REAL_RUN(["/bin/zsh", "-f", "-c", cmd[-1]], input=input, stdout=stdout,
                        env=dict(os.environ, HOME=str(self.root), TMPDIR=temp), timeout=90)

    @unittest.skipUnless(sys.platform == "darwin", "Mac worker")
    def test_remote_drift_or_missing_directory_stops_before_execution(self):
        report = self.invoke(OPTIONS, transport=self.local_transport)
        self.assertEqual(report["status"], "ready")
        self.assertEqual(Path(report["cwd"]), self.mac)
        for content, reason in ((b"old\n", "different"), (None, "missing"),
                                (b"// private project text\r\n", "different")):
            with self.subTest(content=content):
                source = self.mac / FILE
                if content is None:
                    source.unlink()
                else:
                    source.write_bytes(content)
                report = self.invoke(OPTIONS + BUILD, 4, self.local_transport)
                self.assertEqual(report["mismatches"], [{"path": FILE, "reason": reason}])
        (self.mac / "Old.swift").touch()
        self.assertEqual(self.invoke(OPTIONS + BUILD, 4, self.local_transport)["total"], 2)
        self.mac.rename(self.root / "moved")
        self.assertEqual(self.invoke(OPTIONS + BUILD, 4, self.local_transport)["status"], "blocked")
        self.assertFalse(list(self.root.glob("swift-*")))

    @unittest.skipUnless(sys.platform == "darwin", "Mac worker")
    def test_worker_preserves_exit_and_never_uses_arguments_as_shell_syntax(self):
        literal = "A's [1] / \u4e2d $(touch sentinel) $var; echo text"
        for raw, child, expected in (("** BUILD SUCCEEDED **", 0, 0),
                                     ("** BUILD SUCCEEDED **\n** BUILD FAILED **", 0, 3),
                                     ("** BUILD FAILED **", 65, 65)):
            program = "import sys; print(sys.argv[1]); print(%r); sys.exit(%d)" % (raw, child)
            report = self.invoke(OPTIONS + ["--", sys.executable, "-c", program, literal],
                                 expected, self.local_transport)
            self.assertEqual(report["exit"], child)
            self.assertEqual(Path(report["log"]).read_text().splitlines()[0], literal)
            self.assertFalse((self.mac / "sentinel").exists())
            self.assertFalse(list(self.root.glob("swift-tools-*")))

    @unittest.skipUnless(sys.platform == "darwin", "Mac worker")
    def test_worker_runs_existing_plan_and_stops_before_suite_on_unmatched_focus(self):
        tool = self.root / "swift"
        tool.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >>calls\n"
                        "echo 'Test run with 0 tests passed after 0.1 seconds.'\n")
        tool.chmod(0o700)
        with patch.dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"]):
            report = self.invoke(OPTIONS + PLAN, 3, self.local_transport)
        self.assertEqual(report["stopped_at"], "focus")
        self.assertEqual((self.mac / "calls").read_text(), "test --filter testPrice\n")
        self.assertEqual(len(json.loads(Path(report["trace"]).read_text())["receipts"]), 1)
