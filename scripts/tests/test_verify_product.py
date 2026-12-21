import json
import os
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HELPER = Path(__file__).resolve().parents[2] / "shared/verify_product.py"
ARM64, X86_64 = (0x0100000C, 0), (0x01000007, 3)
A, B = b"\xaa" * 16, b"\xbb" * 16


def thin(uuid=A, arch=ARM64, tail=b"signature one"):
    commands = struct.pack("<2I", 0x32, 16) + bytes(8)
    if uuid:
        commands += struct.pack("<2I", 0x1B, 24) + uuid
    header = struct.pack("<8I", 0xFEEDFACF, *arch, 2, 2 if uuid else 1, len(commands), 0, 0)
    return header + commands + tail


def universal(*slices, wide=False):
    entry = struct.Struct(">2I2Q2I" if wide else ">5I")
    offset = 8 + entry.size * len(slices)
    table, body = b"", b""
    for arch, data in slices:
        fields = (*arch, offset + len(body), len(data), 0)
        table += entry.pack(*fields, *([0] if wide else []))
        body += data
    return struct.pack(">2I", 0xCAFEBABF if wide else 0xCAFEBABE, len(slices)) + table + body


class VerifyProductTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="verify product ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def app(self, side, code=None, *, mac=False, files=None, **plist):
        root = self.root / side / "Sample.app"
        content = root / "Contents" if mac else root
        binary = content / "MacOS/Sample" if mac else root / "Sample"
        binary.parent.mkdir(parents=True)
        binary.write_bytes(thin() if code is None else code)
        info = {
            "CFBundleIdentifier": "com.example.sample", "CFBundleExecutable": "Sample",
            "CFBundleShortVersionString": "1.0", "CFBundleVersion": "7",
            "CFBundleSupportedPlatforms": ["MacOSX" if mac else "iPhoneSimulator"],
        }
        info.update(plist)
        with (content / "Info.plist").open("wb") as stream:
            plistlib.dump(info, stream, fmt=plistlib.FMT_BINARY)
        for name, data in (files or {}).items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return root

    def run_helper(self, code, *args):
        run = subprocess.run(
            [sys.executable, "-B", str(HELPER), *map(str, args)], capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        self.assertNotIn(str(self.root), run.stdout)
        return json.loads(run.stdout) if run.stdout else run.stderr

    def check(self, status, expected, installed, *resources):
        code = {"match": 0, "uuid-match": 0, "mismatch": 1, "inconclusive": 3}[status]
        args = [arg for name in resources for arg in ("--resource", name)]
        report = self.run_helper(code, "compare", expected, installed, *args)
        self.assertEqual(report["status"], status, report)
        return report

    def test_identical_copies_match_for_both_layouts(self):
        for mac in (False, True):
            with self.subTest(mac=mac):
                name = "Contents/Resources/data.json" if mac else "data.json"
                expected = self.app(f"built {mac}", mac=mac, files={name: b"{}"})
                installed = self.root / f"installed {mac}.app"
                shutil.copytree(expected, installed)
                report = self.check("match", expected, installed, name)
                self.assertEqual({f["result"] for f in report["files"].values()}, {"sha256"})
                self.assertEqual(len(report["files"]), 2)

    def test_same_version_with_different_code_is_a_mismatch(self):
        report = self.check("mismatch", self.app("a"), self.app("b", thin(B)))
        self.assertEqual(report["identity_differences"], {})
        self.assertEqual(report["files"]["Sample"]["result"], "different")

    def test_each_identity_field_is_compared(self):
        expected = self.app("expected")
        for key, value in (
            ("CFBundleIdentifier", "com.example.other"), ("CFBundleVersion", "8"),
            ("CFBundleShortVersionString", "1.1"), ("CFBundleSupportedPlatforms", ["iPhoneOS"]),
        ):
            with self.subTest(key=key):
                report = self.check("mismatch", expected, self.app(key, **{key: value}))
                self.assertEqual(list(report["identity_differences"]), [key])

    def test_resigned_code_is_reported_as_uuid_evidence_only(self):
        report = self.check("uuid-match", self.app("a"), self.app("b", thin(tail=b"signature two")))
        self.assertEqual(report["files"]["Sample"]["result"], "uuid")

    def test_thinning_is_accepted_but_added_or_changed_slices_are_not(self):
        both = [(ARM64, thin()), (X86_64, thin(B, X86_64))]
        for wide in (False, True):
            with self.subTest(wide=wide):
                fat = self.app(f"fat {wide}", universal(*both, wide=wide))
                slim = self.app(f"thin {wide}")
                self.check("uuid-match", fat, slim)
                self.check("mismatch", slim, fat)
                self.check("mismatch", fat, self.app(f"changed {wide}", thin(B)))

    def test_changed_code_without_a_uuid_is_inconclusive(self):
        self.check("inconclusive", self.app("a", thin(None)), self.app("b", thin(None, tail=b"x")))

    def test_debug_dylib_exposes_stale_code_behind_an_identical_launcher(self):
        for mac in (False, True):
            with self.subTest(mac=mac):
                name = ("Contents/MacOS/" if mac else "") + "Sample.debug.dylib"
                expected = self.app(f"new {mac}", mac=mac, files={name: thin(B)})
                stale = self.app(f"old {mac}", mac=mac, files={name: thin(A)})
                plain = self.app(f"plain {mac}", mac=mac)
                self.assertEqual(self.check("mismatch", expected, stale)["files"][name]["result"], "different")
                self.assertEqual(
                    self.check("mismatch", plain, stale)["files"][name]["result"], "missing-in-expected")

    def test_named_resources_find_stale_and_missing_files(self):
        full = self.app("full", files={"data.json": b"new", "only.json": b"x"})
        stale = self.app("stale", files={"data.json": b"old"})
        self.check("match", full, stale)
        report = self.check("mismatch", full, stale, "data.json", "only.json", "absent.json")
        results = {name: item["result"] for name, item in report["files"].items()}
        self.assertEqual(results, {
            "Sample": "sha256", "data.json": "different",
            "only.json": "missing-in-installed", "absent.json": "missing-in-both",
        })

    def test_same_bundle_or_broken_packages_are_not_evidence(self):
        good = self.app("good")
        self.assertIn("same bundle", self.check("inconclusive", good, good)["reason"])
        self.assertIn("installed: Info.plist", self.check("inconclusive", good, self.root / "none")["reason"])
        empty = [self.app(side, b"") for side in ("empty a", "empty b")]
        self.assertIn("missing or empty", self.check("inconclusive", *empty)["reason"])
        escape = self.app("escape", CFBundleExecutable="../Sample")
        self.assertIn("not a file name", self.check("inconclusive", good, escape)["reason"])
        damaged = self.app("damaged")
        for data in (b"", b"<plist>", b"bplist00broken"):
            (damaged / "Info.plist").write_bytes(data)
            self.check("inconclusive", good, damaged)

    def test_truncated_macho_is_inconclusive(self):
        good = self.app("good")
        fat = universal((ARM64, thin()))
        for index, data in enumerate((thin()[:20], thin()[:40], fat[:12], fat[:-4])):
            with self.subTest(index=index):
                self.check("inconclusive", good, self.app(f"cut {index}", data))

    def test_show_prints_uuids_and_does_not_claim_a_match(self):
        app = self.app("a", files={"data.json": b"{}"})
        report = self.run_helper(0, "show", app, "--resource", "data.json")
        self.assertEqual(report["status"], "shown")
        self.assertEqual(report["files"]["Sample"]["uuids"], {"arm64": "AAAAAAAA" + "-AAAA" * 3 + "-" + "A" * 12})
        self.assertNotIn("uuids", report["files"]["data.json"])
        self.assertEqual(self.run_helper(3, "show", app, "--resource", "none")["status"], "inconclusive")

    def test_brief_is_one_line_with_results_uuids_and_limits(self):
        expected = self.app("a", files={"x.json": b"1", "y.json": b"2"})
        installed = self.app("b", thin(tail=b"resigned"), files={"x.json": b"1", "y.json": b"3"},
                             CFBundleVersion="8")
        run = subprocess.run(
            [sys.executable, "-B", str(HELPER), "compare", str(expected), str(installed),
             "--resource", "x.json", "--resource", "y.json", "--brief"],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(run.stdout.count("\n"), 1)
        self.assertNotIn("\"sha256\":", run.stdout)
        report = json.loads(run.stdout)
        self.assertEqual(report["files"], {"Sample": "uuid", "x.json": "sha256", "y.json": "different"})
        self.assertEqual((report["version"], report["build"]), ("1.0", "7"))
        self.assertEqual(report["differences"], {"CFBundleVersion": {"expected": "7", "installed": "8"}})
        self.assertEqual(list(report["installed_uuids"]["Sample"]), ["arm64"])
        self.assertIn("linker identity", report["limits"][0])
        self.assertIn("not the running process", report["limits"][-1])
        broken = self.run_helper(3, "compare", expected, self.root / "none", "--brief")
        self.assertEqual(set(broken), {"status", "reason"})
        full = self.run_helper(1, "compare", expected, installed, "--resource", "y.json")
        self.assertIn("sha256", full["files"]["y.json"]["installed"])

    def test_show_brief_reports_presence_without_match_claims(self):
        app = self.app("a", files={"data.json": b"{}"})
        args = ("show", app, "--resource", "data.json", "--resource", "none", "--brief")
        report = self.run_helper(3, *args)
        self.assertEqual(report["status"], "inconclusive")
        self.assertEqual(report["files"], {"Sample": "present", "data.json": "present", "none": "missing"})
        self.assertEqual(list(report["uuids"]), ["Sample"])
        self.assertNotIn("sha256", json.dumps(report))
        self.assertEqual(report["limits"], ["single bundle, no comparison made"])
        self.assertEqual(self.run_helper(0, *args[:4], "--brief")["status"], "shown")

    def test_resource_paths_stay_inside_the_bundle(self):
        app = self.app("a")
        for value in ("../secret", "/etc/hosts", "", "C:/secret", "..\\secret"):
            with self.subTest(value=value):
                self.assertIn("relative to the .app root", self.run_helper(2, "show", app, "--resource", value))

    @unittest.skipUnless(os.name == "posix", "needs unprivileged symlinks")
    def test_symlinks_cannot_escape_or_hide_the_same_bundle(self):
        app = self.app("a")
        (self.root / "secret").write_bytes(b"x")
        (app / "link").symlink_to(self.root / "secret")
        self.assertIn("outside", self.run_helper(3, "show", app, "--resource", "link")["reason"])
        alias = self.root / "Alias.app"
        alias.symlink_to(app)
        self.check("inconclusive", app, alias)


if __name__ == "__main__":
    unittest.main()
