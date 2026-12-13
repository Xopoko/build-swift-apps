"""Compile the concurrency guides under both target isolation defaults."""

from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
GUIDES = ROOT / "skills/swift-concurrency/references"


def example(path):
    code, = re.findall(r"^```swift\n(.*?)^```", path.read_text(encoding="utf-8"), re.M | re.S)
    return code


# The view receives these two types from its containing app.
CLIENT = """
struct SearchResult: Sendable, Identifiable {
    let id: String
    let title: String
}
@Observable @MainActor
final class SearchClient {
    func search(_ query: String) async throws -> [SearchResult] { [] }
}
"""

CHECK = """
@main
struct Check {
    @MainActor static func main() async throws {
        #if compiler(>=6.2)
        let words = try await indexWords(["a", "a", "b"])
        precondition(words == ["a": 2, "b": 1])
        #endif

        #if compiler(>=6.4)
        if #available(macOS 27, *) {
            var releases = 0
            let result = await withCleanup({ 42 }) { releases += 1 }
            precondition(result == 42 && releases == 1)
            let task = Task {
                withUnsafeCurrentTask { $0?.cancel() }
                do {
                    try await withCleanup({ try Task.checkCancellation() }) {
                        precondition(!Task.isCancelled)
                        releases += 1
                    }
                    preconditionFailure("Missing cancellation")
                } catch is CancellationError {
                    precondition(releases == 2 && Task.isCancelled)
                }
            }
            try await task.value
        }
        #endif
    }
}
"""


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "macOS Swift required")
class SwiftConcurrencyTests(unittest.TestCase):
    def test_examples(self):
        version = subprocess.check_output(["swiftc", "--version"], text=True, stderr=subprocess.STDOUT)
        match = re.search(r"Swift version (\d+)\.(\d+)", version)
        self.assertIsNotNone(match, version)
        compiler = tuple(map(int, match.groups()))
        if compiler < (6, 0):
            self.skipTest("Examples require Swift 6")
        modes = [[]]
        if compiler >= (6, 2):
            feature = ("ApproachableConcurrency" if compiler >= (6, 3)
                       else "NonisolatedNonsendingByDefault")
            modes.append(["-default-isolation", "MainActor", "-enable-upcoming-feature", feature])

        source = (example(ROOT / "shared/swiftui/async-state.md") + CLIENT
                  + example(GUIDES / "isolation.md") + example(GUIDES / "cleanup.md") + CHECK)
        with tempfile.TemporaryDirectory() as temp:
            for flags in modes:
                with self.subTest(flags=flags):
                    probe = """
#if !hasFeature(NonisolatedNonsendingByDefault)
#error("Expected caller isolation")
#endif
""" if flags else ""
                    path = Path(temp) / "Check.swift"
                    path.write_text(source + probe, encoding="utf-8")
                    command = ["swiftc", "-parse-as-library", "-swift-version", "6",
                               "-target", platform.machine() + "-apple-macosx14.0",
                               "-warnings-as-errors", *flags, str(path), "-o", "check"]
                    run = subprocess.run(command, cwd=temp, capture_output=True, text=True, timeout=90)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    subprocess.run([str(Path(temp) / "check")], cwd=temp, check=True, timeout=15)
