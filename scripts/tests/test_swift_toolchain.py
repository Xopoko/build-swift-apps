"""Target-specific Swift evidence and an offline, mixed-mode package."""

import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "shared/swift_toolchain.py"
PROBE = runpy.run_path(str(HELPER))
GUIDE = ROOT / "skills/swift-migration/references/versions.md"


class SettingsTests(unittest.TestCase):
    def test_project_uses_active_platform_and_preserves_target_differences(self):
        settings = {
            "SWIFT_VERSION": "6.0", "SWIFT_DEFAULT_ACTOR_ISOLATION": "MainActor",
            "SWIFT_UPCOMING_FEATURE_MEMBER_IMPORT_VISIBILITY": "YES",
            "PLATFORM_NAME": "macosx", "DEPLOYMENT_TARGET_SETTING_NAME": "MACOSX_DEPLOYMENT_TARGET",
            "MACOSX_DEPLOYMENT_TARGET": "14.0", "IPHONEOS_DEPLOYMENT_TARGET": "27.2",
            "OTHER_SWIFT_FLAGS": "-DPRIVATE", "EXAMPLE_SECRET": "hidden",
        }
        app = {"target": "App", "buildSettings": settings}
        tests = {"target": "AppTests", "buildSettings": {"SWIFT_VERSION": "5.0"}}
        evidence = PROBE["project"]([app, tests, app])
        active, legacy = (row["settings"] for row in evidence["targets"])
        self.assertEqual(active["SWIFT_VERSION"], "6.0")
        self.assertEqual(active["MACOSX_DEPLOYMENT_TARGET"], "14.0")
        self.assertEqual(active["SWIFT_DEFAULT_ACTOR_ISOLATION"], "MainActor")
        self.assertEqual(active["SWIFT_UPCOMING_FEATURE_MEMBER_IMPORT_VISIBILITY"], "YES")
        self.assertNotIn("IPHONEOS_DEPLOYMENT_TARGET", active)
        self.assertTrue(active["has_other_swift_flags"])
        self.assertNotIn("hidden", json.dumps(evidence))
        self.assertNotIn("PRIVATE", json.dumps(evidence))
        self.assertEqual(legacy, {"SWIFT_VERSION": "5.0"})

    def test_manifest_keeps_conditions_without_echoing_flags(self):
        data = {"toolsVersion": {"_version": "6.2.0"}, "swiftLanguageVersions": ["5", "6"],
                "targets": [{"name": "Core", "type": "regular", "settings": [
                    {"tool": "swift", "kind": {"swiftLanguageMode": {"_0": "5"}}},
                    {"tool": "swift", "kind": {"enableUpcomingFeature": {"_0": "ExistentialAny"}},
                     "condition": {"config": "debug", "platformNames": ["macos"]}},
                    {"tool": "swift", "kind": {"unsafeFlags": {"_0": ["-DPRIVATE"]}}},
                ]}]}
        report = PROBE["project"](data, "Core")
        self.assertEqual(report["package_modes"], ["5", "6"])
        self.assertEqual(report["targets"][0]["settings"], [
            {"swiftLanguageMode": "5"},
            {"enableUpcomingFeature": "ExistentialAny", "when": {"config": "debug", "platformNames": ["macos"]}},
            {"has_unsafe_flags": True},
        ])

    def test_no_invented_targets_on_invalid_input(self):
        for raw in (b"[]", b"{}", b"private input", b'[{"target":"Other","buildSettings":{}}]'):
            result = subprocess.run([sys.executable, HELPER, "--input", "-", "--target", "Core"],
                                    input=raw, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertNotIn(b"private input", result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)

    def test_missing_compiler_is_not_a_version(self):
        with patch.object(subprocess, "run", side_effect=FileNotFoundError):
            self.assertIn("error", PROBE["compiler"](["swiftc"]))

    def test_compiler_difference_reported_separately_from_language_mode(self):
        def info(version):
            raw = {"compilerVersion": "Swift version " + version, "target": {"triple": "arm64-apple-macosx"}}
            return subprocess.CompletedProcess([], 0, stdout=json.dumps(raw))

        with patch.object(sys, "platform", "darwin"), patch.object(
            subprocess, "run", side_effect=[info("6.4.3"), info("6.4.2")]
        ):
            self.assertTrue(PROBE["host"]()["different_compilers"])


@unittest.skipUnless(sys.platform in ("darwin", "linux") and shutil.which("swift"), "Swift required")
class MixedLanguageModeTests(unittest.TestCase):
    def test_deferred_confirmation_needs_an_in_scope_wait(self):
        info = PROBE["compiler"](["swiftc"])
        if not re.search(r"Swift version (?:[6-9]|[1-9]\d+)\.", info.get("compiler", ""), re.I):
            self.skipTest("Swift 6 compiler required")
        guide = ROOT / "skills/swift-testing/references/swift-testing-versions.md"
        example, = re.findall(r"^```swift\n(.*?)^```", guide.read_text(encoding="utf-8"), re.M | re.S)
        # A main-actor task cannot deliver until the synchronous scheduling
        # step yields. Waiting outside confirmation is deliberately too late.
        control = """
@Test @MainActor
func lateDelivery() async {
    let pending = await confirmation("late event") { @MainActor confirm in
        schedule { confirm() }
    }
    await pending.value
}
"""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tests = root / "Tests/Delivery"
            tests.mkdir(parents=True)
            (tests / "Delivery.swift").write_text(example + control, encoding="utf-8")
            for mode in (5, 6):
                with self.subTest(mode=mode):
                    (root / "Package.swift").write_text(f"""// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "Probe", platforms: [.macOS(.v14)],
    targets: [.testTarget(name: "Delivery")], swiftLanguageModes: [.v{mode}])
""", encoding="utf-8")
                    for case, success in (("deferredDelivery", True), ("lateDelivery", False)):
                        run = subprocess.run(["swift", "test", "--filter", case], cwd=root,
                                             capture_output=True, timeout=150)
                        log = (run.stdout + run.stderr).decode("utf-8", "replace")
                        self.assertEqual(run.returncode == 0, success, log)
                        self.assertIn(case, log)
                        if not success:
                            self.assertIn("late event", log)
                            self.assertIn("0 times", log)

    def test_manifest_and_effective_modes(self):
        info = PROBE["compiler"](["swiftc"])
        self.assertIn("compiler", info)
        match = re.search(r"Swift version (\d+)", info["compiler"], re.I)
        self.assertIsNotNone(match, info)
        if int(match[1]) < 6:
            self.skipTest("Swift 6 compiler required")
        manifest, = re.findall(r"^```swift\n(.*?)^```", GUIDE.read_text(encoding="utf-8"), re.M | re.S)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Package.swift").write_text(manifest, encoding="utf-8")
            (root / "Sources/Core").mkdir(parents=True)
            (root / "Tests/CoreTests").mkdir(parents=True)
            (root / "Sources/Core/Core.swift").write_text("""
#if !compiler(>=6) || swift(>=6)
#error("Core should build with a Swift 6 compiler in Swift 5 mode")
#endif
public func answer() -> Int { 42 }
""", encoding="utf-8")
            (root / "Tests/CoreTests/CoreTests.swift").write_text("""
import Core
import Testing
#if !swift(>=6)
#error("CoreTests should use Swift 6 mode")
#endif
@Test func modeBoundary() { #expect(answer() == 42) }
""", encoding="utf-8")
            raw = subprocess.check_output(["swift", "package", "dump-package"], cwd=root, timeout=90)
            output = subprocess.check_output([sys.executable, HELPER, "--input", "-", "--target", "Core"],
                                             cwd=root, input=raw, timeout=90)
            target, = json.loads(output)["project"]["targets"]
            self.assertIn({"swiftLanguageMode": "5"}, target["settings"])
            result = subprocess.run(["swift", "test"], cwd=root, capture_output=True, timeout=150)
            log = (result.stdout + result.stderr).decode("utf-8", "replace")
            self.assertEqual(result.returncode, 0, log)
            self.assertIn("modeBoundary", log)
