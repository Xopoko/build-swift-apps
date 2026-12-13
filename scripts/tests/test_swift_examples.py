"""Compile selected examples from the actual shipped Markdown on a Mac."""

from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


def snippet(path, declaration):
    blocks = re.findall(r"^```swift\n(.*?)^```", (ROOT / path).read_text(encoding="utf-8"), re.M | re.S)
    block, = (code for code in blocks if declaration in code)
    return block


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("xcrun"), "Apple SDKs required")
class SwiftExampleTests(unittest.TestCase):
    def typecheck(self, sdk, platform_version, code):
        def query(flag):
            return subprocess.check_output(["xcrun", "--sdk", sdk, flag], text=True).strip()

        if int(query("--show-sdk-version").split(".")[0]) < 26:
            self.skipTest("Examples require SDK 26 or newer")
        result = subprocess.run(
            ["xcrun", "swiftc", "-typecheck", "-parse-as-library", "-swift-version", "6",
             "-sdk", query("--show-sdk-path"), "-target", platform.machine() + "-" + platform_version, "-"],
            input=code, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_macos_menu_bar_and_glass(self):
        code = snippet("skills/macos-swiftui-architect/references/menu-bar-extra.md", "struct DashboardApp")
        code += snippet("shared/swiftui/liquid-glass.md", "struct ToolPalette")
        self.typecheck("macosx", "apple-macosx26.0", code)

    def test_ios_sheets_glass_and_shortcuts(self):
        sheets = "skills/ios-swiftui-architect/references/sheets.md"
        intents = "skills/ios-intents-architect/references/code-templates.md"
        # Only the app-specific types are stubs. The SDK APIs and modifiers are real.
        code = """
import SwiftUI
typealias ComposerView = EmptyView
typealias EditProfileView = EmptyView
typealias SettingsView = EmptyView
struct ReportView: View {
    let itemID: String
    var body: some View { Text(itemID) }
}
enum AppTab { case inbox, projects, settings }
"""
        code += snippet(sheets, "enum SheetDestination")
        code += snippet(sheets, "func withSheetDestinations")
        code += snippet("shared/swiftui/liquid-glass.md", "struct ToolPalette")
        code += snippet(intents, "struct OpenComposerIntent")
        code += snippet(intents, "class AppIntentRouter")
        code += snippet(intents, "enum SectionIntentValue")
        self.typecheck("iphonesimulator", "apple-ios26.0-simulator", code)

    def test_incoming_links(self):
        parser = snippet("skills/ios-swiftui-architect/references/deeplinks.md", "func bookID")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "main.swift"
            path.write_text(parser + r"""
let id = UUID()
let good = "https://example.com/books/\(id)"
precondition(bookID(from: URL(string: good)!) == id)
for invalid in [good + "/edit", good + "?extra", "https://example.com/books%2F\(id)",
                "https://example.com@other.example/books/\(id)", "https://example.com/books/invalid"] {
  precondition(bookID(from: URL(string: invalid)!) == nil)
}
""", encoding="utf-8")
            subprocess.run(["xcrun", "swift", str(path)], cwd=temp, check=True)
