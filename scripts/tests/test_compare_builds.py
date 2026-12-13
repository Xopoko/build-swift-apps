import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "shared/build-optimization/scripts/compare_builds.py"


def benchmark(seconds, directory):
    runs = {}
    for phase, name in (("clean", "clean"), ("incremental", "zero-change")):
        runs[phase] = [dict(id=str(i), build_type=name, duration_seconds=t, success=True, exit_code=0,
                            timing_summary_categories=[]) for i, t in enumerate(seconds)]
    return dict(schema_version="1.4.0", exit_code=0, notes=[], runs=runs,
                summary={key: {"count": len(seconds)} for key in runs},
                build=dict(entrypoint="project", path="Example.xcodeproj", scheme="Example", configuration="Debug",
                           destination="platform=macOS", derived_data_path=directory,
                           command=f'xcodebuild -derivedDataPath "{directory}"'),
                environment=dict(host="private-host", cwd="private-cwd", macos_version="macOS", xcode_version="Xcode"))


class ComparisonTests(unittest.TestCase):
    def run_report(self, after, code=0, *flags):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / p for p in ("old", "new")]
            paths[0].write_text(json.dumps(benchmark([4, 8, 6], "old path")))
            paths[1].write_text(json.dumps(after))
            proc = subprocess.run([sys.executable, SCRIPT, *paths, *flags], text=True, capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr)
            for hidden in ("private-host", "private-cwd", "old path", "new path"):
                self.assertNotIn(hidden, proc.stdout + proc.stderr)
            return proc.stdout

    def test_recomputes_median_and_flags_overlap(self):
        sample = benchmark([3, 5, 4], "new path")
        sample["summary"]["clean"]["median_seconds"] = 123
        rows = json.loads(self.run_report(sample, 0, "--json"))
        self.assertEqual(rows[0]["delta_seconds"], -2)
        self.assertEqual(rows[0]["delta_percent"], -33.33)
        self.assertIn("ranges overlap", rows[0]["cautions"])
        self.assertIn("missing task evidence", rows[0]["cautions"])
        self.assertIn("zero-change", self.run_report(sample))

    def test_rejects_bad_samples_and_environment_changes(self):
        for key in ("host", "xcode_version", "macos_version", "cwd"):
            sample = benchmark([2], "new path")
            sample["environment"][key] += " changed"
            self.run_report(sample, 2)
        for key in ("destination", "scheme", "command", "configuration"):
            sample = benchmark([2], "new path")
            sample["build"][key] += " changed"
            self.run_report(sample, 2)
        for malformed in ([], [0], [-1], [float("nan")], [True]):
            self.run_report(benchmark(malformed, "new path"), 2)
        sample = benchmark([2], "new path")
        sample["runs"]["clean"][0]["success"] = False
        self.run_report(sample, 2)
