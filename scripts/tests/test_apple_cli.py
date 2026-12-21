"""Verify direct commands from a caller's workspace with no Apple tools installed."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[2] / "shared/apple.py"


class AppleCommands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="app probes ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def invoke(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-B", str(CLI), *args], cwd=self.root,
                              env=dict(os.environ, PATH="", TMPDIR=str(self.root)),
                              capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout)
        return proc

    def test_commands_are_packaged_and_accept_help_without_probing(self):
        for command in runpy.run_path(str(CLI))["COMMANDS"]:
            with self.subTest(command=command):
                self.assertIn("usage:", self.invoke(command, "--help").stdout)
        (self.root / "other.py").write_text("raise SystemExit(67)")
        self.assertIn("usage:", self.invoke("./other.py", code=2).stderr)
        self.assertIn("usage:", self.invoke("--full", code=2).stderr)

    def test_default_and_full_reports_agree_on_failure(self):
        catalog = self.root / "Labels with spaces.xcstrings"
        entry = {"localizations": {"de": {"stringUnit": {"value": "%d", "state": "translated"}}}}
        catalog.write_text(json.dumps({"sourceLanguage": "en", "strings": {"Count %lld": entry}}))
        args = ["catalog", "--source", catalog.name, "--locale", "de"]
        brief = json.loads(self.invoke(*args, code=1).stdout)
        full = json.loads(self.invoke("--full", *args, code=1).stdout)
        self.assertEqual(brief["result"], full["result"])
        self.assertEqual(brief["codes"]["argument-type"], 1)
        self.assertNotIn("findings", brief)
        self.assertIn("findings", full)
        self.assertEqual(list(self.root.iterdir()), [catalog])

    @unittest.skipUnless(os.name == "posix", "advisory locks require POSIX")
    def test_run_preserves_working_directory_arguments_and_exit_status(self):
        code = ("import json,sys; from pathlib import Path; "
                "Path('args').write_text(json.dumps(sys.argv[1:])); sys.exit(41)")
        values = ["a b", "--full", "--brief", ";", "--"]
        self.invoke("run", "--lock-dir", "locks", "--path", "Derived Data", "--",
                    sys.executable, "-c", code, *values, code=41)
        self.assertEqual(json.loads((self.root / "args").read_text()), values)
