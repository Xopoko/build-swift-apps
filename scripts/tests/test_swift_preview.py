"""Verify C entry points loaded by the SwiftUI preview browser."""

from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


TEMPLATES = (Path(__file__).resolve().parents[2] /
             "skills/ios-simulator-browser/scripts/templates")


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("xcrun"), "Apple Simulator SDK required")
class PreviewTests(unittest.TestCase):
    def test_reload_symbols(self):
        sdk = subprocess.check_output(
            ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], text=True
        ).strip()
        app = TEMPLATES / "FocusedPreviewApp.swift"
        exports = TEMPLATES / "FocusedPreviewHotReloadRuntime.swift"
        entries = (TEMPLATES / "PreviewBrowserEntries.swift").read_text(encoding="utf-8")
        wanted = set(re.findall(r'dlsym\(handle, "(\w+)"\)', app.read_text(encoding="utf-8")))
        self.assertEqual(len(wanted), 6)
        # Reuse the shipped type. Substitute only discovery to avoid a remote dependency.
        variant = entries[entries.index("struct PreviewVariant:"):entries.index("@MainActor\nfunc ")]
        with tempfile.TemporaryDirectory() as temp:
            stub = Path(temp) / "Discovery.swift"
            stub.write_text("import SwiftUI\n" + variant +
                            "@MainActor func previewBrowserPreviewVariants() -> [PreviewVariant] { [] }\n",
                            encoding="utf-8")
            command = ["swiftc", "-swift-version", "6", "-parse-as-library", "-sdk", sdk,
                       "-target", platform.machine() + "-apple-ios17.0-simulator", str(stub)]
            host = subprocess.run([*command, "-typecheck", app], capture_output=True, text=True, timeout=150)
            self.assertEqual(host.returncode, 0, host.stderr)
            ir = subprocess.run([*command, "-emit-ir", "-whole-module-optimization", exports, "-o", "-"],
                                capture_output=True, text=True, timeout=150)
            self.assertEqual(ir.returncode, 0, ir.stderr)
            emitted = set(re.findall(r"^define [^\n]*?@(focused_preview_hot_reload_\w+)\(", ir.stdout, re.M))
            self.assertEqual(emitted, wanted)
