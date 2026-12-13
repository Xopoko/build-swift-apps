"""Check that profiling helpers reject partial or mismatched evidence."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[2] / "skills"
ETTRACE = SKILLS / "ios-ettrace-profiler/scripts"
LEAKS = SKILLS / "ios-memgraph-inspector/scripts/summarize_memgraph_leaks.py"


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
