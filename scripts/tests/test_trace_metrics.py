"""Check the Instruments metrics helper with synthetic xctrace exports only."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / "skills/apple-performance-benchmark/scripts/trace_metrics.py"
COLUMNS = [("start", "Swap Time", "start-time"), ("duration", "Duration", "duration"),
           ("display-name", "Display Name", "display-name"), ("process", "Process", "process"),
           ("surface-id", "Surface ID", "uint64")]


def query(rows, columns=COLUMNS, schema="displayed-surfaces-interval"):
    cols = "".join(f"<col><mnemonic>{m}</mnemonic><name>{n}</name><engineering-type>{t}</engineering-type></col>"
                   for m, n, t in columns)
    return (f"<?xml version=\"1.0\"?>\n<trace-query-result><node xpath='//trace-toc[1]/run[1]/data[1]/table[9]'>"
            f"<schema name=\"{schema}\">{cols}</schema>{''.join(rows)}</node></trace-query-result>")


def row(index, start_ns, duration_ns, app="Example"):
    """First row defines shared values; later rows refer back as xctrace does."""
    if index == 0:
        display = '<display-name id="d1" fmt="Built-in">Built-in</display-name>'
        process = f'<process id="p1" fmt="{app} (42)"><pid id="p2" fmt="42">42</pid></process>'
    else:
        display = '<display-name ref="d1"/>'
        process = '<process ref="p1"/>' if app == "Example" else \
            f'<process id="q{index}" fmt="{app} (7)"><pid id="r{index}" fmt="7">7</pid></process>'
    duration = "<sentinel/>" if duration_ns is None else \
        f'<duration id="u{index}" fmt="{duration_ns / 1e6:.2f} ms">{duration_ns}</duration>'
    return (f'<row><start-time id="s{index}" fmt="x">{start_ns}</start-time>{duration}{display}{process}'
            f'<uint64 id="i{index}" fmt="{index}">{index}</uint64></row>')


TOC = """<?xml version="1.0"?><trace-toc><run number="1"><info><target>
<device platform="iOS" model="Example Phone" name="Private Name" uuid="PRIVATE-UUID" os-version="27.2"/></target>
<summary><duration>12.5</duration><end-reason>Time limit reached</end-reason>
<template-name>Time Profiler</template-name><recording-mode>Immediate</recording-mode></summary></info>
<data><table schema="displayed-surfaces-interval" target-pid="SINGLE" documentation="Shows surfaces."/>
<table schema="os-signpost-arg" category="PointsOfInterest"/><table schema="os-signpost-arg" category="Other"/>
<table schema="metal-gpu-intervals" swift-table="long"/></data></run></trace-toc>"""


class TraceMetricsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_cli(self, *args, code=0):
        main = runpy.run_path(str(SCRIPT))["main"]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main([str(a) for a in args]), code, err.getvalue())
        return out.getvalue(), err.getvalue()

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def frames_ns(self, durations, **kwargs):
        rows = [row(i, i * 16_000_000, d, **kwargs) for i, d in enumerate(durations)]
        return self.write("export.xml", query(rows))

    def test_resolves_references_and_reports_tail_latency(self):
        durations = [16_666_667] * 98 + [33_333_333, 50_000_000]
        path = self.frames_ns(durations)
        out, _ = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                              "--where", "process~Example", "--where", "display-name=Built-in",
                              "--budget", "16.7", "--budget", "40", "--json")
        report = json.loads(out)
        stats = report["groups"]["all"]
        self.assertEqual((report["unit"], report["selected"], stats["count"]), ("ms", 100, 100))
        self.assertAlmostEqual(stats["median"], 16.666667)
        self.assertAlmostEqual(stats["p99"], 33.333333)
        self.assertAlmostEqual(stats["worst"], 50.0)
        self.assertEqual(stats["over_budget"], {"16.7": 2, "40": 1})
        text, _ = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval")
        self.assertIn("p99 rests on few samples", text)

    def test_window_and_grouping_use_explicit_columns(self):
        rows = [row(0, 0, 10_000_000), row(1, 1_000_000_000, 20_000_000, app="Other"),
                row(2, 2_000_000_000, 30_000_000)]
        path = self.write("export.xml", query(rows))
        out, _ = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                              "--group-by", "process", "--from", "500ms", "--to", "3s", "--unit", "us", "--json")
        groups = json.loads(out)["groups"]
        self.assertEqual(sorted(groups), ["Example (42)", "Other (7)"])
        self.assertEqual(groups["Example (42)"]["worst"], 30_000)
        out, _ = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                              "--column", "surface-id", "--json")
        self.assertEqual(json.loads(out)["unit"], "uint64")
        self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                     "--column", "surface-id", "--budget", "1", code=2)

    def test_rejects_incomplete_or_ambiguous_tables(self):
        cases = {
            "open interval": query([row(0, 0, 16_000_000), row(1, 1, None)]),
            "no rows": query([]),
            "missing cell": query([row(0, 0, 1).replace('<uint64 id="i0" fmt="0">0</uint64>', "")]),
            "dangling ref": query([row(1, 0, 1)]),
            "two tables": query([row(0, 0, 1)]).replace("</node>", "</node>" + query([row(0, 0, 1)])
                                                        .split("<trace-query-result>")[1].split("</trace")[0]),
            "other schema": query([row(0, 0, 1)], schema="metal-gpu-intervals"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                path = self.write("bad.xml", text)
                _, err = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval", code=2)
                self.assertTrue(err.startswith("error: "))
        path = self.frames_ns([1, 2])
        _, err = self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                              "--column", "gpu-time", code=2)
        self.assertIn("duration (Duration)", err)
        self.run_cli("table", "--xml", path, "--schema", "displayed-surfaces-interval",
                     "--where", "process=Missing", code=2)

    def test_trace_export_uses_a_scoped_schema_query(self):
        exported = query([row(0, 0, 8_000_000)])
        calls = []

        def fake_run(command, **kwargs):
            self.assertGreater(kwargs.get("timeout") or 0, 0)
            calls.append(command)
            Path(command[command.index("--output") + 1]).write_text(exported, encoding="utf-8")
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch.object(subprocess, "run", side_effect=fake_run):
            out, _ = self.run_cli("table", "--trace", "In Put.trace", "--run", "2", "--schema",
                                  "displayed-surfaces-interval", "--table-attr", "target-pid=SINGLE", "--json")
        command, = calls
        self.assertEqual(command[:5], ["xcrun", "xctrace", "export", "--input", "In Put.trace"])
        self.assertEqual(command[-2:], ["--xpath", '/trace-toc/run[@number="2"]/data/table'
                                        '[@schema="displayed-surfaces-interval" and @target-pid="SINGLE"]'])
        self.assertEqual(json.loads(out)["groups"]["all"]["worst"], 8)
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "boom")):
            _, err = self.run_cli("table", "--trace", "x.trace", "--schema", "hitches", code=2)
        self.assertIn("boom", err)
        timeout = subprocess.TimeoutExpired(["xcrun"], 600)
        with patch.object(subprocess, "run", side_effect=timeout):
            _, err = self.run_cli("table", "--trace", "x.trace", "--schema", "hitches", code=2)
        self.assertIn("timed out", err)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runpy.run_path(str(SCRIPT))["main"](["table", "--trace", "x.trace", "--schema", 'a"] | //*'])

    def test_toc_lists_tables_without_private_device_identity(self):
        out, _ = self.run_cli("toc", "--xml", self.write("toc.xml", TOC))
        self.assertIn("template-name Time Profiler", out)
        self.assertIn('os-signpost-arg category="Other"', out)
        self.assertIn('displayed-surfaces-interval target-pid="SINGLE"', out)
        self.assertNotIn("Private Name", out)
        self.assertNotIn("PRIVATE-UUID", out)
        self.assertNotIn("long", out)
        self.run_cli("toc", "--xml", self.write("q.xml", query([])), code=2)

    def test_offline_frames_need_units_and_complete_positive_intervals(self):
        stamps = self.write("stamps.txt", "# presented\n0\n16.7, 33.4\n50.1\n")
        out, _ = self.run_cli("frames", stamps, "--unit", "ms", "--timestamps", "--expect-count", "3", "--json")
        stats = json.loads(out)["groups"]["all"]
        self.assertEqual(stats["count"], 3)
        self.assertAlmostEqual(stats["frames_per_second"], 3 / 0.0501)
        out, _ = self.run_cli("frames", self.write("s.txt", "0.008 0.025"), "--unit", "s", "--budget", "16.7")
        self.assertIn("worst 25", out)
        self.assertIn("over 16.7 ms: 1", out)
        for text, extra in [("", []), ("5", ["--timestamps"]), ("0 10 10", ["--timestamps"]),
                            ("10 5", ["--timestamps"]), ("16 nan", []), ("16 x", []),
                            ("16 17", ["--expect-count", "3"])]:
            with self.subTest(text=text, extra=extra):
                self.run_cli("frames", self.write("bad.txt", text), "--unit", "ms", *extra, code=2)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runpy.run_path(str(SCRIPT))["main"](["frames", str(stamps)])

    def test_strict_lines_accept_one_finite_number_per_line(self):
        path = self.write("strict.txt", "0\n16.5\n3.3e1\n")
        out, _ = self.run_cli("frames", path, "--unit", "ms", "--strict-lines", "--timestamps",
                              "--expect-count", "2", "--budget", "16", "--json")
        stats = json.loads(out)["groups"]["all"]
        self.assertEqual((stats["count"], stats["over_budget"]), (2, {"16": 2}))
        self.assertAlmostEqual(stats["worst"], 16.5)
        for text in ["16\n\n17\n", "16\n# note\n", "16 17\n", "16,\n", "16ms\n", "nan\n",
                     "inf\n", "1e400\n", ""]:
            with self.subTest(text=text):
                self.run_cli("frames", self.write("bad.txt", text), "--unit", "ms", "--strict-lines", code=2)
        self.run_cli("frames", self.write("big.txt", "1e300\n"), "--unit", "s", "--strict-lines", code=2)
        self.run_cli("frames", self.write("lax.txt", "16 # ok\n\n17\n"), "--unit", "ms")

    def test_json_path_reads_a_numeric_array_with_explicit_units(self):
        log = {"run": {"frames": [{"ts": [0.0, 0.0167, 0.0334]}]}, "count": 3}
        path = self.write("log.json", json.dumps(log))
        out, _ = self.run_cli("frames", path, "--unit", "s", "--json-path", "run.frames.0.ts",
                              "--timestamps", "--expect-count", "2", "--budget", "16.6", "--json")
        stats = json.loads(out)["groups"]["all"]
        self.assertEqual((stats["count"], stats["over_budget"]), (2, {"16.6": 2}))
        root = self.write("root.json", "[8, 9]")
        self.assertIn("worst 9", self.run_cli("frames", root, "--unit", "ms", "--json-path", "")[0])
        bad = {"missing": ("x.y", path), "not array": ("count", path), "index": ("run.frames.4", path),
               "bool": ("a", self.write("b.json", '{"a": [1, true]}')),
               "string": ("a", self.write("s.json", '{"a": [1, "2"]}')),
               "nan": ("a", self.write("n.json", '{"a": [1, NaN]}')),
               "overflow": ("a", self.write("o.json", '{"a": [1e300]}')),
               "invalid": ("a", self.write("i.json", '{"a": [1,'))}
        for name, (keys, source) in bad.items():
            with self.subTest(name):
                _, err = self.run_cli("frames", source, "--unit", "s", "--json-path", keys, code=2)
                self.assertTrue(err.startswith("error: "))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runpy.run_path(str(SCRIPT))["main"](["frames", str(root), "--unit", "ms", "--strict-lines",
                                                 "--json-path", ""])


if __name__ == "__main__":
    unittest.main()
