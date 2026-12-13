import json
import os
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


BENCHMARK = Path(__file__).resolve().parents[2] / "shared/build-optimization/scripts/benchmark_builds.py"
DIAGNOSTICS = BENCHMARK.with_name("diagnose_compilation.py")


class PackageBuildTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.output = Path("build artifacts")
        self.manifest = Path("Package.swift")
        self.manifest.touch()

    def invoke(self, script, run_xcode, *extra, expected=0, scheme="Sample"):
        args = [str(script), "--package", "--scheme", scheme, "--output-dir", str(self.output), *extra]
        if script == BENCHMARK:
            args.extend(["--repeats", "1"])
        existing = set(self.output.glob("*.json"))
        with patch.object(sys, "path", [str(script.parent), *sys.path]), patch.object(sys, "argv", args):
            main = runpy.run_path(str(script))["main"]
            with patch.dict(main.__globals__, run_command=run_xcode):
                with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                    self.assertEqual(main(), expected)
        self.assertLess(len(err.getvalue()), 500)
        artifact, = set(self.output.glob("*.json")) - existing
        self.assertIn(str(artifact), out.getvalue())
        return json.loads(artifact.read_text())

    def test_package_uses_current_directory_and_safe_unique_artifacts(self):
        scheme = "../../outside\\path: " + "x" * 300

        def run_xcode(command):
            if "-version" not in command:
                self.assertEqual(command[:3], ["xcodebuild", "-scheme", scheme])
                self.assertNotIn("-project", command)
                self.assertNotIn("-workspace", command)
            return subprocess.CompletedProcess(command, 0, "Build Timing Summary\nSwiftCompile (1 task) | 0.1 seconds", "")

        for script in (BENCHMARK, DIAGNOSTICS):
            for _ in range(2):
                artifact = self.invoke(script, run_xcode, scheme=scheme)
                self.assertEqual(artifact["build"]["entrypoint"], "package")
                self.assertEqual(artifact["build"]["path"], "Package.swift")
                self.assertEqual(artifact["build"]["scheme"], scheme)
                self.assertEqual(artifact["exit_code"], 0)
        self.assertEqual(len(list(self.output.glob("*.json"))), 4)
        self.assertEqual(len(list(self.output.glob("*.log"))), 8)
        for path in self.output.iterdir():
            self.assertRegex(path.name, r"^[A-Za-z0-9_-]+\.(json|log)$")

    def test_package_rejects_missing_manifest_and_competing_entrypoints(self):
        for script in (BENCHMARK, DIAGNOSTICS):
            self.manifest.unlink()
            with self.assertRaises(SystemExit) as failure:
                self.invoke(script, self.fail)
            self.assertEqual(failure.exception.code, 2)
            self.manifest.touch()
            for name in ("App.xcworkspace", "App.xcodeproj"):
                Path(name).mkdir()
                with self.assertRaises(SystemExit) as failure:
                    self.invoke(script, self.fail)
                self.assertEqual(failure.exception.code, 2)
                Path(name).rmdir()
            for override in ("--workspace=App.xcworkspace", "--project=App.xcodeproj", "--extra-arg=-workspace"):
                with self.assertRaises(SystemExit):
                    self.invoke(script, self.fail, override)
        self.assertFalse(self.output.exists())

    def test_driver_settings_in_artifacts_are_observed_per_variant(self):
        invocation = (
            'builtin-SwiftDriver -- "/Toolchain Path/bin/swiftc" -module-name Shop '
            r'-target arm64-apple-macos15.0 -swift-version 6 -strict-concurrency\=complete '
            '-default-isolation MainActor -enable-upcoming-feature MemberImportVisibility '
            '-enable-upcoming-feature NonisolatedNonsendingByDefault -explicit-module-build '
            '-Xcc -target -Xcc foreign-target -DUNRELATED @inputs\n'
        )
        log = (invocation * 2 + 'swiftc -module-name Shop -language-mode 5\n'
               + 'swiftc -module-name "unterminated\n'
               + 'swiftc -module-name OnlyModule\n')

        def run_xcode(command):
            output = log if "-showBuildTimingSummary" in command else ""
            return subprocess.CompletedProcess(command, 0, output, "")

        clean = self.invoke(BENCHMARK, run_xcode)["runs"]["clean"][0]
        for item in (clean, self.invoke(DIAGNOSTICS, run_xcode)):
            self.assertEqual(item["swift_driver_settings"], [
                {"module": "Shop", "target": "arm64-apple-macos15.0", "language_mode": "6",
                 "strict_concurrency": "complete", "default_isolation": "MainActor",
                 "upcoming_features": ["MemberImportVisibility", "NonisolatedNonsendingByDefault"],
                 "explicit_module_build": True},
                {"module": "Shop", "language_mode": "5"},
                {"module": "OnlyModule"},
            ])

    def test_promoted_timing_warning_survives_failed_build(self):
        diagnostic = "Source.swift:2:5: error: expression took 12ms to type-check (limit: 1ms)\n"

        def run_xcode(command):
            return subprocess.CompletedProcess(command, 65, "building", diagnostic * 2)

        result = self.invoke(DIAGNOSTICS, run_xcode, "--skip-clean", "--threshold", "1", expected=65)
        self.assertFalse(result["build_success"])
        warning, = result["warnings"]
        self.assertEqual((warning["severity"], warning["duration_ms"]), ("error", 12))
        with self.assertRaises(SystemExit):
            self.invoke(DIAGNOSTICS, self.fail, "--threshold", "0")

    def test_driver_sample_is_bounded_and_leaves_response_files_unread(self):
        sample = runpy.run_path(str(BENCHMARK))["swift_driver_settings"]
        Path("flags").write_text("-swift-version 6")
        self.assertEqual(sample("swiftc -module-name Shop @flags"), [{"module": "Shop"}])
        options = " ".join(f"-enable-upcoming-feature Feature{n}" for n in range(40))
        data = sample("\n".join(f"swiftc -module-name App{n} {options}" for n in range(40)))
        self.assertEqual(len(data), 32)
        self.assertEqual(len(data[0]["upcoming_features"]), 32)

    def test_failed_preparation_keeps_full_log_and_stops_before_next_build(self):
        stderr = "diagnostic\n" * 10000
        for stage in ("warmup", "clean-prep-1", "settings", "cached-clean-warmup", "clean", "build"):
            with self.subTest(stage=stage):
                script = DIAGNOSTICS if stage in {"clean", "build"} else BENCHMARK
                failed = False

                def run_xcode(command):
                    nonlocal failed
                    if "-version" in command:
                        return subprocess.CompletedProcess(command, 0, "Xcode fixture", "")
                    self.assertFalse(failed)
                    if "-showBuildSettings" in command:
                        current = "settings"
                    elif "clean" in command:
                        current = "clean" if script == DIAGNOSTICS else "clean-prep-1"
                    elif "-showBuildTimingSummary" in command:
                        current = "build"
                    elif "-derivedDataPath" in command:
                        current = "cached-clean-warmup"
                    else:
                        current = "warmup"
                    if current == stage:
                        failed = True
                        return subprocess.CompletedProcess(command, 65, "start\n", stderr)
                    return subprocess.CompletedProcess(command, 0, "COMPILATION_CACHE_ENABLE_CACHING = YES", "")

                artifact = self.invoke(script, run_xcode, expected=65)
                self.assertEqual(artifact["exit_code"], 65)
                if script == DIAGNOSTICS:
                    self.assertFalse(artifact["build_success"])
                    self.assertEqual(artifact["failed_stage"], stage)
                    log = artifact["raw_log_path"]
                else:
                    self.assertEqual(artifact["preparation_failure"]["stage"], stage)
                    log = artifact["preparation_failure"]["raw_log_path"]
                    if stage in {"warmup", "clean-prep-1"}:
                        self.assertEqual(artifact["summary"]["clean"]["count"], 0)
                self.assertEqual(Path(log).read_text(), "start\n" + stderr)


class BuildBenchmarkTest(unittest.TestCase):
    def test_cached_build_failure_preserves_caller_derived_data_and_artifact(self):
        main = runpy.run_path(str(BENCHMARK))["main"]

        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            caller_data = root / "Caller DerivedData"
            caller_data.mkdir()
            sentinel = caller_data / "keep"
            sentinel.touch()
            output = root / "artifacts"
            args = [
                str(BENCHMARK), "--project", "Sample.xcodeproj", "--scheme", "Sample",
                "--derived-data-path", str(caller_data), "--output-dir", str(output),
                "--repeats", "1", "--skip-warmup",
            ]

            def run_xcode(command):
                if "-version" in command:
                    return subprocess.CompletedProcess(command, 0, "Xcode fixture", "")
                if "-showBuildSettings" in command:
                    return subprocess.CompletedProcess(command, 0, "COMPILATION_CACHE_ENABLE_CACHING = YES", "")
                derived_data = Path(command[command.index("-derivedDataPath") + 1])
                if derived_data != caller_data:
                    setting = next(arg for arg in command if arg.startswith("COMPILATION_CACHE_CAS_PATH="))
                    cache = Path(setting.split("=", 1)[1])
                    if "-showBuildTimingSummary" in command:
                        self.assertFalse(derived_data.exists())
                        self.assertTrue(cache.is_dir())
                        return subprocess.CompletedProcess(command, 65, "", "cached build failed")
                    derived_data.mkdir()
                    cache.mkdir()
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch.object(sys, "argv", args), patch.dict(main.__globals__, run_command=run_xcode):
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    self.assertEqual(main(), 65)

            self.assertTrue(sentinel.is_file())
            artifact = json.loads(next(output.glob("*.json")).read_text())
            self.assertEqual(artifact["exit_code"], 65)
            self.assertEqual(artifact["summary"]["incremental"]["count"], 1)
            self.assertIsNone(artifact["summary"]["cached_clean"]["median_seconds"])
            failed_run, = artifact["runs"]["cached_clean"]
            self.assertEqual(failed_run["exit_code"], 65)
            self.assertEqual(Path(failed_run["raw_log_path"]).read_text(), "cached build failed")


if __name__ == "__main__":
    unittest.main()
