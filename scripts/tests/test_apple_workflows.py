"""Apple workflows use disposable projects, synthetic images and offline package references."""

import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib


SKILLS = Path(__file__).resolve().parents[2] / "skills"
PINS = SKILLS / "swiftpm-build-inspector/scripts/check_spm_pins.py"
STUDIO = SKILLS / "appstore-screenshot-studio/scripts/studio.swift"
MAC = sys.platform == "darwin" and shutil.which("xcrun")
URL = "https://example.invalid/Kit.git"
EXPECTED = [{"name": "Kit", "url": URL, "branch": "topic/one"}]


class PinTests(unittest.TestCase):
    def test_old_and_new_formats_default_to_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            classic = path / "project.pbxproj"
            modern = path / "project.xcproj"
            classic.write_text('/* XCRemoteSwiftPackageReference "Kit" */ = { repositoryURL = "'
                               + URL + '"; requirement = { kind = branch; branch = "topic/one"; }; };')
            module = runpy.run_path(str(PINS))
            self.assertEqual(module["read_pins"](path), EXPECTED)
            modern.write_text(json.dumps({"packages": [
                {"kind": "local", "path": "../Util"},
                {"kind": "remote", "repository": URL, "version": {"branch": "topic/one"}},
                {"kind": "remote", "repository": URL, "version": {"exact": "1.0.0"}},
            ]}))
            with self.assertRaises(ValueError):
                module["read_pins"](path)
            classic.unlink()
            with patch.object(subprocess, "run", side_effect=AssertionError("unexpected external call")), \
                    patch.object(sys, "argv", ["pins", "--project", temp]), patch("builtins.print") as output:
                self.assertEqual(module["main"](), 0)
                output.assert_called_with("Kit: branch=topic/one")
            modern.write_text('{"packages":[{"kind":"remote"}]}')
            with self.assertRaises(ValueError):
                module["read_pins"](path)


def panel_fixture(path):
    # Three opaque stripes, plus a transparent band at the bottom.
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload)))

    row = b"\0" + b"".join(bytes(rgba) * 10 for rgba in (
        (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)))
    data = row * 17 + bytes(len(row)) * 3
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 30, 20, 8, 6, 0, 0, 0))
                     + chunk(b"sRGB", b"\x00") + chunk(b"IDAT", zlib.compress(data)) + chunk(b"IEND", b""))


@unittest.skipUnless(MAC, "Requires macOS with Xcode")
class AppleWorkflows(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Apple workflow ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def invoke(self, *args, success=True):
        result = subprocess.run(args, cwd=self.root, env=dict(os.environ, PATH="/usr/bin:/bin:/usr/sbin:/sbin"),
                                capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode == 0, success, result.stdout[-1500:] + result.stderr[-1500:])
        return result.stdout

    def test_project_guide_and_real_branch_format(self):
        if subprocess.run(["xcrun", "xcodeproj", "help", "init"], capture_output=True).returncode:
            self.skipTest("Requires Xcode's project creation CLI")
        guide = (SKILLS / "xcode-project-editor/references/creation.md").read_text(encoding="utf-8")
        commands = guide.split("```bash\n")[1].split("```")[0]
        self.assertIn("** BUILD SUCCEEDED **", self.invoke(
            "/bin/bash", "-c", commands.strip() + " -derivedDataPath ./Build CODE_SIGNING_ALLOWED=NO"))
        self.assertTrue((self.root / "Build/Build/Products/Debug-iphonesimulator/Demo.app/Demo").is_file())
        project = self.root / "Demo.xcodeproj"
        self.assertTrue((project / "project.xcproj").is_file())
        for name, filename in (("Xcode 16.0", "project.pbxproj"), ("Xcode Project", "project.xcproj")):
            self.invoke("xcodebuild", "-project", project, "-convert-project", name)
            self.assertTrue((project / filename).is_file())
            self.assertEqual(runpy.run_path(str(PINS))["read_pins"](project), [])
            self.assertIn("Demo", self.invoke("xcrun", "xcodeproj", "target", "list"))
        self.invoke("xcrun", "xcodeproj", "pkg", "add", URL, "--branch", "topic/one")
        self.assertEqual(runpy.run_path(str(PINS))["read_pins"](project), EXPECTED)

    def test_native_studio(self):
        for mode in ("5", "6"):
            self.invoke("xcrun", "swiftc", "-swift-version", mode, "-typecheck", STUDIO)
        self.invoke("xcrun", "swiftc", STUDIO, "-o", "studio")
        config = Path(json.loads(self.invoke("./studio", "scaffold"))["config"])
        config.write_text('{"appName":"Keep"}')
        self.invoke("./studio", "scaffold")
        self.assertEqual(json.loads(config.read_text())["appName"], "Keep")
        self.invoke("./studio", "scrape", "--url", "https://example.invalid/id123", success=False)
        lookup = self.invoke("./studio", "scrape", "--url", "https://apps.apple.com/us/app/demo/id123?mt=8",
                             "--dry-run")
        self.assertEqual(json.loads(lookup), {"lookup": "https://itunes.apple.com/lookup?id=123"})
        panel_fixture(self.root / "three.png")
        flatten = ["./studio", "flatten", "--input", "three.png"]
        saved = Path(json.loads(self.invoke(*flatten))["file"])
        self.assertEqual(saved, self.root / ".appstore-screenshots/opaque/three.png")
        self.assertEqual(struct.unpack(">IIBB", saved.read_bytes()[16:26]), (30, 20, 8, 2))
        self.assertEqual((self.root / "three.png").read_bytes()[25], 6)
        self.invoke(*flatten, success=False)
        crop = ["./studio", "crop", "--input", "three.png", "--output-dir", "result"]
        self.invoke(*crop, "--prefix", "../bad", success=False)
        result = json.loads(self.invoke(*crop))
        self.assertEqual(len(result["outputs"]), 3)
        outputs = [Path(row["file"]) for row in result["outputs"]]
        for output in outputs:
            header = output.read_bytes()[:26]
            self.assertEqual(struct.unpack(">II", header[16:24]), (1290, 2796))
            self.assertEqual(header[25], 2)  # RGB, no alpha
        self.invoke(*crop, success=False)
        (self.root / "check.swift").write_text("""
import AppKit
for (index, path) in CommandLine.arguments.dropFirst().enumerated() {
    let bitmap = NSBitmapImageRep(data: try Data(contentsOf: URL(fileURLWithPath: path)))!
    func rgb(_ y: Int) -> [Int] {
        var channels = [Int](repeating: 0, count: bitmap.samplesPerPixel)
        bitmap.getPixel(&channels, atX: 645, y: y)
        return Array(channels.prefix(3))
    }
    guard rgb(1000)[index] == 255, rgb(1000).reduce(0, +) == 255,
          rgb(2700) == [255, 255, 255] else {
        print(index, rgb(1000), rgb(2700))
        exit(1)
    }
}
""")
        self.invoke("xcrun", "swift", "check.swift", *outputs)

        workspace = config.parent
        for n in (1, 2):
            panel_fixture(workspace / f"sources/{n}.png")
        plan = dict(device="iphone", locale="de-DE",
                    style=dict(background="#EEEEEE", foreground="#112233", titleSize=88),
                    panels=[dict(source=f"sources/{n}.png", caption=f"Panel {n}") for n in (1, 2)])
        path = self.root / "plan.json"

        def studio(action, *extra, success=True):
            path.write_text(json.dumps(plan))
            output = self.invoke("./studio", action, "--input", path, *extra, success=success)
            return json.loads(output) if success else None

        first = studio("compose")
        self.assertTrue((workspace / first["sheet"]).is_file())
        self.assertEqual(studio("status")["stale"], [])
        plan["panels"][1]["caption"] = "Anderer Titel"
        self.assertEqual(studio("status")["stale"], [2])
        studio("compose", "--panel", "1", success=False)
        second = studio("compose", "--panel", "2")
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(first["assets"][0]["outputHash"], second["assets"][0]["outputHash"])
        self.assertNotEqual(first["assets"][1]["outputHash"], second["assets"][1]["outputHash"])
        (workspace / "sources/1.png").write_bytes(saved.read_bytes())
        self.assertEqual(studio("status")["stale"], [1])
        plan["panels"][0]["source"] = "../three.png"
        studio("compose", success=False)
        plan["panels"][0]["source"] = "sources/1.png"
        plan["panels"][0]["caption"] = "Very long title " * 200
        studio("compose", success=False)
        self.assertEqual(len(json.loads((workspace / "manifest.json").read_text())["revisions"]), 2)
        self.assertTrue((workspace / first["assets"][0]["output"]).exists())
        plan["panels"][0]["caption"] = "Example"
        plan["panels"][0]["artwork"] = first["assets"][0]["output"]
        plan["locale"] = "en-US"
        imported = studio("compose")
        self.assertIsNotNone(imported["assets"][0]["artworkHash"])
        self.assertFalse(studio("status")["stale"])
        plan["panels"][0]["caption"] = "Changed copy"
        studio("compose", "--panel", "1", success=False)
        plan["panels"][0]["caption"] = "Example"
        (workspace / imported["assets"][1]["output"]).unlink()
        self.assertEqual(studio("status")["stale"], [2])

        plan["panels"] = [dict(source="sources/1.png", caption="Inbox")]
        for device, size in (("duo-outer", (1398, 2034)), ("duo-inner", (2007, 2853))):
            plan["device"] = device
            self.assertEqual(studio("status")["stale"], [1])
            output = workspace / studio("compose")["assets"][0]["output"]
            self.assertEqual(struct.unpack(">IIBB", output.read_bytes()[16:26]), (*size, 8, 2))
        plan["device"] = "duo-outer"
        self.assertFalse(studio("status")["stale"])
