"""Check that profiling helpers reject partial or mismatched evidence."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[2] / "skills"
ETTRACE = SKILLS / "ios-ettrace-profiler/scripts"
LEAKS = SKILLS / "ios-memgraph-inspector/scripts/summarize_memgraph_leaks.py"


@unittest.skipUnless(shutil.which("bash") and sys.platform != "win32", "POSIX Bash required")
class TraceGuideTests(unittest.TestCase):
    """Run the shipped examples with a local shell stub, never a real recording."""

    def invoke(self, subcommand, legacy=False, fail=False):
        guide = SKILLS.parent / "shared/cpu-profiling.md"
        blocks = re.findall(r"^```bash\n(.*?)^```", guide.read_text(encoding="utf-8"), re.M | re.S)
        script, = [block for block in blocks if f"xcrun xctrace {subcommand} " in block]
        stub = r"""
PATH=''
TRACE='test run.trace' DEVICE='test device' PID=123 RUN=2
TRACK='Time Profiler' TREE='Example Tree' START=1s SPAN=2s PROCESS='Test App'
xcrun() {
    [[ "$1" == xctrace ]] || return 5
    shift
    if [[ "$1" == help ]]; then
        [[ "$2" == toc && "$legacy" == no ]]
        return
    fi
    printf '%s\0' "$@"
    [[ "$fail" == no ]] || return 9
}
"""
        setup = f"legacy={'yes' if legacy else 'no'}; fail={'yes' if fail else 'no'}\n"
        result = subprocess.run(["bash", "--noprofile", "--norc", "-eu", "-c", setup + stub + script],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 9 if fail else 0, result.stderr)
        return result.stdout.rstrip("\0").split("\0")

    def test_select_toc_by_capability_without_retrying_a_failed_read(self):
        modern = ["toc", "--input", "test run.trace", "--run", "2"]
        self.assertEqual(self.invoke("toc"), modern)
        self.assertEqual(self.invoke("toc", fail=True), modern)
        self.assertEqual(self.invoke("toc", legacy=True), ["export", "--input", "test run.trace", "--toc"])

    def test_reads_are_scoped_to_one_run(self):
        scope = ["--input", "test run.trace", "--run", "2"]
        self.assertEqual(self.invoke("show"), ["show", *scope, "--track", "Time Profiler",
                         "--calltree", "Example Tree", "--time-start", "1s", "--duration", "2s",
                         "--format", "markdown"])
        self.assertEqual(self.invoke("triage"), ["triage", *scope, "--process", "Test App",
                         "--style", "hangs", "--format", "markdown"])


@unittest.skipUnless(shutil.which("bash") and os.name == "posix", "POSIX Bash required")
class RecordTests(unittest.TestCase):
    """Run the shipped record examples with stub recorders in a private HOME and TMPDIR."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="record test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.temp = self.root / "tmp"
        self.temp.mkdir()
        # A neighbour's capture must survive the helper's cleanup.
        self.other = self.temp / "other.ktrace"
        self.other.touch()
        self.env = dict(os.environ, HOME=str(self.root), TMPDIR=str(self.temp), PY=sys.executable,
                        PATH=f"{self.root / 'bin'}:/usr/bin:/bin", PLUGIN_ROOT=str(SKILLS.parent),
                        SKILL_DIR=str(SKILLS / "apple-performance-benchmark"), STATUS="0",
                        TRACE="test run.trace", DEVICE="test device", PID="123", APP="Test App")

    def stub(self, path, body):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def example(self, guide):
        text = (SKILLS.parent / guide).read_text(encoding="utf-8")
        script, = [block for block in re.findall(r"^```bash\n(.*?)^```", text, re.M | re.S)
                   if " record --template " in block]
        return subprocess.run(["bash", "--noprofile", "--norc", "-eu", "-c",
                               'python3() { "$PY" -B "$@"; }\n' + script],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=20)

    def test_examples_keep_arguments_output_and_status_with_either_recorder(self):
        self.stub("bin/xcrun", 'touch "$TMPDIR/raw.ktrace"; echo "$TMPDIR" > scratch; echo saved > "$TRACE"\n'
                               'echo note >&2; printf "%s\\n" xcrun "$@"; exit "$STATUS"\n')
        examples = {
            "shared/cpu-profiling.md": ["--template", "Time Profiler", "--device", "test device",
                                        "--attach", "123", "--time-limit", "15s", "--output", "test run.trace"],
            "skills/apple-performance-benchmark/SKILL.md": [
                "--template", "Time Profiler", "--instrument", "Display", "--instrument", "Thermal State",
                "--device", "test device", "--attach", "Test App", "--time-limit", "30s",
                "--output", "test run.trace"],
        }
        for custom in (False, True):
            if custom:
                self.stub(".local/bin/xctrace-record",
                          'printf "%s\\n" custom; exec xcrun xctrace record "$@"\n')
            for guide, args in examples.items():
                for status in (0, 9):
                    with self.subTest(guide=guide, custom=custom, status=status):
                        self.env["STATUS"] = str(status)
                        (self.root / "scratch").write_text("")
                        result = self.example(guide)
                        prefix = ["custom"] * custom + ["xcrun", "xctrace", "record"]
                        self.assertEqual(result.stdout.splitlines(), prefix + args)
                        self.assertEqual((result.returncode, result.stderr), (status, "note\n"))
                        # The stub wrote raw.ktrace to its own TMPDIR, which is now gone.
                        self.assertEqual(Path((self.root / "scratch").read_text().strip()).parent, self.temp)
                        self.assertEqual(list(self.temp.iterdir()), [self.other])
                        self.assertEqual((self.root / "test run.trace").read_text(), "saved\n")

    def test_interrupt_lets_the_recorder_finish_before_cleanup(self):
        self.stub("bin/xcrun", 'trap \'test -d "$TMPDIR" && echo finished; exit 7\' INT TERM\n'
                               'touch "$TMPDIR/raw.ktrace"; echo ready; while :; do sleep 0.05; done\n')
        for custom, number in ((False, signal.SIGINT), (False, signal.SIGTERM),
                               (True, signal.SIGINT), (True, signal.SIGTERM)):
            if custom:
                self.stub(".local/bin/xctrace-record", 'exec xcrun xctrace record "$@"\n')
            with self.subTest(signal=number, custom=custom):
                # Start like a shell background job, with SIGINT ignored.
                process = subprocess.Popen(["sh", "-c", 'trap "" INT; exec "$@"', "sh", sys.executable,
                                            "-B", SKILLS.parent / "shared/apple.py", "record"],
                                           env=self.env, stdout=subprocess.PIPE, text=True,
                                           start_new_session=True)
                try:
                    self.assertEqual(process.stdout.readline(), "ready\n")
                    process.send_signal(number)
                    output, _ = process.communicate(timeout=10)
                finally:
                    if process.poll() is None:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.communicate()
                self.assertEqual((output, process.returncode), ("finished\n", 7))
                self.assertEqual(list(self.temp.iterdir()), [self.other])


class ProfileEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_allocator_zone_is_not_a_leaked_type(self):
        parse = runpy.run_path(str(LEAKS))["parse_entries"]
        row, = parse("Leak: 0xabc  size=1024  zone: DefaultMallocZone_0x123")
        self.assertEqual(row["type"], "<unknown>")
        self.assertEqual(row["size"], "1024")

    def test_partial_leak_list_is_not_a_complete_report(self):
        graph = self.root / "sample.memgraph"
        graph.touch()
        run = runpy.run_path(str(LEAKS))["main"]
        entry = "Leak: 0xabc  size=64  zone: Default  Model  Swift  Example\n"
        for count, entries, status in [(0, "", 0), (1, entry, 0), (2, entry, 1)]:
            data = f"Process 200: {count} leaks for {count * 64} total leaked bytes.\n" + entries
            output = io.StringIO()
            result = subprocess.CompletedProcess([], int(count > 0), stdout=data, stderr="")
            with self.subTest(count=count), patch.object(sys, "argv", [str(LEAKS), str(graph)]), \
                    patch.object(subprocess, "run", return_value=result) as invoke, \
                    redirect_stderr(io.StringIO()), redirect_stdout(output):
                self.assertEqual(run(), status)
                self.assertTrue(all("--noContent" in call.args[0] for call in invoke.call_args_list))
                if status:
                    self.assertFalse(output.getvalue())
                else:
                    self.assertIn(f"Parsed leak entries: {count}", output.getvalue())

    def test_ettrace_rejects_empty_negative_and_raw_recordings(self):
        parse = runpy.run_path(str(ETTRACE / "analyze_flamegraph_json.py"))["parse_flamegraph"]
        trace = self.root / "output_main.json"

        def frame(name, duration):
            return {"name": name, "duration": duration, "children": []}

        for invalid in [{"threads": [], "libraryInfo": {}}, {"nodes": frame("Work", 0)},
                        {"nodes": frame("Work", -1)}]:
            trace.write_text(json.dumps(invalid), encoding="utf-8")
            with self.assertRaises(ValueError):
                parse(trace)
        root = frame("<root>", 5)
        root["children"] = [frame("Work", 3), frame("poll", 2)]
        trace.write_text(json.dumps({"nodes": root}), encoding="utf-8")
        total, idle, unattributed, _, active, _ = parse(trace)
        self.assertEqual((total, idle, unattributed), (5, 2, 0))
        self.assertEqual(active, {"Work": 3})

    @unittest.skipUnless(sys.platform == "darwin", "Mach-O tools required")
    def test_launcher_symbols_cannot_stand_in_for_app_code(self):
        products = self.root / "Products"
        app = products / "Demo.app"
        app.mkdir(parents=True)
        for name, flags, text in [
            ("Demo", [], "int main(void) { return 0; }"),
            ("Demo.debug.dylib", ["-dynamiclib"], "int sample(void) { return 42; }"),
        ]:
            src = self.root / f"{name}.c"
            src.write_text(text, encoding="utf-8")
            obj = src.with_suffix(".o")
            subprocess.run(["xcrun", "clang", "-g", "-c", src, "-o", obj], check=True)
            subprocess.run(["xcrun", "clang", obj, *flags, "-o", app / name], check=True)
        # Keep the second image outside the search path until the split-build check.
        library = app / "Demo.debug.dylib"
        library.rename(self.root / library.name)
        subprocess.run(["xcrun", "dsymutil", str(app / "Demo"), "-o", str(products / "Demo.app.dSYM")],
                       check=True)

        def collect(output):
            return subprocess.run(["bash", ETTRACE / "collect_ios_dsyms.sh", "--app", app,
                                   "--out-dir", self.root / output], cwd=self.root, text=True,
                                  capture_output=True, timeout=30)

        self.assertEqual(collect("ordinary").returncode, 0)
        (self.root / library.name).rename(library)
        missing = collect("incomplete")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Demo.debug.dylib", missing.stderr)
        symbols = products / "Demo.debug.dylib.dSYM"
        subprocess.run(["xcrun", "dsymutil", str(library), "-o", str(symbols)], check=True)
        complete = collect("split")
        self.assertEqual(complete.returncode, 0, complete.stderr)
        self.assertTrue((self.root / "split" / symbols.name).is_dir())
