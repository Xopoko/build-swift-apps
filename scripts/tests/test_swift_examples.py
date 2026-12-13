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
    def typecheck(self, sdk, platform_version, code, flags=(), mode="6"):
        def query(flag):
            return subprocess.check_output(["xcrun", "--sdk", sdk, flag], text=True).strip()

        if int(query("--show-sdk-version").split(".")[0]) < 26:
            self.skipTest("Examples require SDK 26 or newer")
        result = subprocess.run(
            ["swiftc", "-typecheck", "-parse-as-library", "-swift-version", mode, *flags,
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

    def test_storekit_and_foundation_models(self):
        code = snippet("skills/storekit-purchases/references/delivery.md", "func deliver(")
        code += snippet("skills/storekit-purchases/references/testing.md", "func withTestPurchase(")
        code += snippet("skills/apple-foundation-models/references/session.md", "struct SuggestedLabel")
        platform_dir = Path(subprocess.check_output(
            ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-platform-path"], text=True).strip())
        developer = platform_dir / "Developer"
        sdk = Path(subprocess.check_output(
            ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], text=True).strip())
        for mode in ("5", "6"):
            self.typecheck("iphonesimulator", "apple-ios26.0-simulator", code,
                           ("-F", str(sdk / "Developer/Library/Frameworks"),
                            "-F", str(developer / "Library/Frameworks"), "-I", str(developer / "usr/lib")),
                           mode=mode)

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
            subprocess.run(["swift", str(path)], cwd=temp, check=True)

    def test_intent_entities_and_services_under_both_isolation_defaults(self):
        intents = "skills/ios-intents-architect/references/code-templates.md"
        code = """
import Foundation
enum AppTab { case inbox, projects, settings }
struct Workspace: Sendable { let id: String; let name: String }
struct Project: Sendable { let id: String; let name: String }
actor WorkspaceStore {
    static let shared = WorkspaceStore()
    func workspaces(matching identifiers: [String]) throws -> [Workspace] { [] }
    func recentWorkspaces() throws -> [Workspace] { [] }
    func currentWorkspace() throws -> Workspace? { nil }
}
actor ProjectStore {
    static let shared = ProjectStore()
    func projects(in identifier: String) throws -> [Project] { [] }
}
actor ItemService {
    static let shared = ItemService()
    func createItem(title: String, workspaceID: String) throws {}
}
actor AttachmentImporter {
    static let shared = AttachmentImporter()
    func importFile(at url: URL) throws {}
}
"""
        for declaration in ("struct OpenComposerIntent", "class AppIntentRouter", "enum SectionIntentValue",
                            "struct CreateItemIntent", "struct WorkspaceEntity", "struct ProjectEntity",
                            "struct AppShortcuts", "struct ImportAttachmentIntent"):
            code += snippet(intents, declaration)
        for isolation in ("nonisolated", "MainActor"):
            with self.subTest(isolation=isolation):
                self.typecheck("iphonesimulator", "apple-ios26.0-simulator", code,
                               ["-default-isolation", isolation])

    def test_ios_application_in_swift_6(self):
        source = snippet("skills/ios-swiftui-architect/references/app-wiring.md", "struct ReaderApp")
        self.typecheck("iphonesimulator", "apple-ios18.0-simulator", source)

    def test_ios_components_at_deployment_minima(self):
        examples = {
            15: [("media", "AttachmentPreview"), ("controls", "ScaleControl")],
            16: [("form", "RenameSheet"), ("input-toolbar", "ConversationView"),
                 ("sheets", "NavigationSheet"), ("title-menus", "FolderScreen")],
            17: [("focus", "AddServerView"), ("focus", "EditTagView"), ("focus", "PollView"),
                 ("scrollview", "MessageList"), ("haptics", "SaveDraftButton"),
                 ("matched-transitions", "MovingBadge")],
            18: [("tabview", "LibraryTabs"), ("scroll-reveal", "DetailPages")],
        }
        for minimum, components in examples.items():
            with self.subTest(minimum=minimum):
                source = "import SwiftUI\n" + "".join(
                    snippet(f"skills/ios-swiftui-architect/references/{doc}.md", f"struct {name}")
                    for doc, name in components
                )
                self.typecheck("iphonesimulator", f"apple-ios{minimum}.0-simulator", source)

    def test_focused_commands_on_ipad_and_mac(self):
        mac = "skills/macos-swiftui-architect/references/"
        commands = snippet(mac + "commands-menus.md", "struct NotesApp")
        self.typecheck("iphonesimulator", "apple-ios18.0-simulator", commands)
        settings = snippet(mac + "settings.md", "struct Preferences")
        bridge = snippet("skills/macos-appkit-bridge/references/representables.md", "struct LegacyTextView")
        self.typecheck("macosx", "apple-macosx15.0", commands + settings + bridge)

    def test_signpost_interval(self):
        code = snippet("skills/macos-telemetry-probe/SKILL.md", "func measureImport")
        self.typecheck("macosx", "apple-macosx12.0", code)

    def test_glass_button_on_older_systems(self):
        code = "import SwiftUI\n" + snippet("skills/swiftui-liquid-glass-designer/SKILL.md", "func confirmButton")
        self.typecheck("iphonesimulator", "apple-ios15.0-simulator", code)
        self.typecheck("macosx", "apple-macosx12.0", code)

    def test_continuous_observation_lifetime(self):
        version = subprocess.check_output(["swiftc", "--version"], text=True, stderr=subprocess.STDOUT)
        compiler = re.search(r"Swift version (\d+)\.(\d+)", version)
        if not compiler or tuple(map(int, compiler.groups())) < (6, 4):
            self.skipTest("Continuous observation requires Swift 6.4")
        source = snippet("shared/swiftui/state-ownership.md", "func observeCount")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ObservationCheck.swift"
            path.write_text(source + """
@main
struct Check {
    @MainActor static func main() async {
        if #available(macOS 27, *) {
            let count = ItemCount()
            let (values, continuation) = AsyncStream<Int>.makeStream()
            let token = observeCount(count) { continuation.yield($0) }
            var iterator = values.makeAsyncIterator()
            let initial = await iterator.next()
            precondition(initial == 0)
            count.value = 2
            let change = await iterator.next()
            precondition(change == 2)
            token.cancel()
            continuation.finish()
        }
    }
}
""", encoding="utf-8")
            program = Path(temp) / "check"
            result = subprocess.run(["swiftc", "-parse-as-library", "-swift-version", "6",
                                     "-target", platform.machine() + "-apple-macosx14.0",
                                     str(path), "-o", program], capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr)
            subprocess.run([program], timeout=15, check=True)
