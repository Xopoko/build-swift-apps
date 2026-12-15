"""Exercise the release helpers without devices, accounts or real reports."""
import gzip
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

SKILLS = Path(__file__).resolve().parents[2] / "skills"
AUDIT = SKILLS / "appstore-compliance-auditor/scripts/audit.py"
VERIFY = SKILLS / "appstore-analytics-reports/scripts/verify_segments.py"
PRIVACY = "PrivacyInfo.xcprivacy"


class LocalEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def invoke(self, expected, *args):
        process = subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True)
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        self.assertNotIn(str(self.root), process.stdout)
        self.assertNotIn("sensitive-example", process.stdout)
        return json.loads(process.stdout)


class ProductAudit(LocalEvidence):
    def setUp(self):
        super().setUp()
        self.archive = self.root / "Sample.xcarchive"
        self.app = self.archive / "Products/Applications/Sample.app"
        self.app.mkdir(parents=True)
        self.info = {"CFBundleIdentifier": "org.example.app", "CFBundleVersion": "7",
                     "CFBundleShortVersionString": "1.2", "CFBundleExecutable": "Sample"}
        (self.app / "Sample").write_bytes(b"fixture")
        (self.app / "Info.plist").write_bytes(plistlib.dumps(self.info, fmt=plistlib.FMT_BINARY))
        self.ipa = self.root / "export.ipa"
        self.category = {"NSPrivacyAccessedAPITypes": [{
            "NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryUserDefaults",
            "NSPrivacyAccessedAPITypeReasons": ["CA92.1"],
        }]}

    def export(self, extra, info=None):
        with ZipFile(self.ipa, "w") as archive:
            archive.writestr("Payload/Sample.app/Sample", b"fixture")
            for path, data in {"Info.plist": info if info is not None else self.info, **extra}.items():
                archive.writestr("Payload/Sample.app/" + path, plistlib.dumps(data))

    def test_compare_xml_binary_and_report_export_drift(self):
        (self.app / PRIVACY).write_bytes(plistlib.dumps(self.category, fmt=plistlib.FMT_BINARY))
        self.export({PRIVACY: self.category})
        result = self.invoke(0, AUDIT, self.archive, "--export", self.ipa)
        self.assertEqual(result["findings"], [])
        self.assertIn("runtime", result["unverified"])
        self.export({PRIVACY: {}, "PlugIns/Widget.appex/Info.plist": {}},
                    dict(self.info, CFBundleVersion="8"))
        issues = self.invoke(1, AUDIT, self.archive, "--export", self.ipa)["findings"]
        self.assertEqual({i["file"] for i in issues},
                         {"Info.plist", PRIVACY, "PlugIns/Widget.appex/Info.plist"})

    def test_malformed_nested_manifest(self):
        sdk = "Frameworks/Sample.framework/Resources.bundle/" + PRIVACY
        for data in ({"NSPrivacyTracking": True}, {"NSPrivacyTrackingDomains": ["example.org"]},
                     {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": ["example.org/"]},
                     {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": ["example.org?sensitive-example"]},
                     {"NSPrivacyAccessedAPITypes": []},
                     {"NSPrivacyAccessedAPITypes": [{}]}, {"NSPrivacyCollectedDataTypes": "bad"},
                     {"NSPrivacyCollectedDataTypes": [{"NSPrivacyCollectedDataType": "sensitive-example"}]},
                     {"NSPrivacyAccessedAPITypes": [{"NSPrivacyAccessedAPIType": "x",
                                                     "NSPrivacyAccessedAPITypeReasons": []}]}):
            with self.subTest(data=data):
                self.export({sdk: data})
                issues = self.invoke(1, AUDIT, self.ipa)["findings"]
                self.assertEqual(issues[0]["file"], "product/" + sdk)
                self.assertEqual(issues[0]["level"], "blocker")
        self.export({sdk: {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": ["sub.example.org"]}})
        self.assertEqual(self.invoke(0, AUDIT, self.ipa)["findings"], [])

    def test_source_leads_belong_to_app_not_embedded_sdk(self):
        (self.root / "App.swift").write_text(
            'let flag = UserDefaults.standard.bool(forKey: "sensitive-example")\n'
            'manager.requestWhenInUseAuthorization()\n', encoding="utf-8")
        self.export({"Frameworks/SDK.framework/" + PRIVACY: self.category})
        issues = self.invoke(0, AUDIT, self.ipa, "--source", self.root)["findings"]
        self.assertEqual([i["file"] for i in issues], ["source/App.swift:1", "source/App.swift:2"])
        self.assertTrue(all(i["level"] == "unverified" for i in issues))
        self.export({PRIVACY: self.category}, dict(self.info, NSLocationWhenInUseUsageDescription="TODO"))
        issues = self.invoke(0, AUDIT, self.ipa, "--source", self.root)["findings"]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["level"], "warning")

    def test_bad_plist_and_unreadable_archive_are_distinct(self):
        (self.app / PRIVACY).write_bytes(b"not a plist")
        self.assertEqual(self.invoke(1, AUDIT, self.app)["result"], "blocked")
        self.ipa.write_bytes(b"not a zip")
        self.assertEqual(self.invoke(2, AUDIT, self.ipa)["result"], "incomplete")

    def test_ambiguous_payload_never_passes(self):
        self.export({})
        with ZipFile(self.ipa, "a") as z:
            z.writestr("Payload/Second.app/Info.plist", plistlib.dumps(self.info))
        self.invoke(2, AUDIT, self.ipa)

    def test_main_executable_must_exist_in_correct_bundle(self):
        for executable in (None, "Other", "../Sample", "Contents/MacOS/Sample"):
            info = dict(self.info, CFBundleExecutable=executable)
            if executable is None:
                del info["CFBundleExecutable"]
            self.export({}, info)
            issues = self.invoke(1, AUDIT, self.ipa)["findings"]
            self.assertIn("CFBundleExecutable", issues[0]["detail"])
        (self.app / "Sample").write_bytes(b"")
        self.invoke(1, AUDIT, self.archive)
        (self.app / "Sample").unlink()
        self.invoke(1, AUDIT, self.app)

    def test_missing_manifest_is_not_automatically_a_violation(self):
        issues = self.invoke(0, AUDIT, self.app)["findings"]
        self.assertEqual([i["level"] for i in issues], ["unverified"])

    def test_mac_product_and_extension(self):
        contents = self.app / "Contents"
        (contents / "MacOS").mkdir(parents=True)
        (self.app / "Sample").rename(contents / "MacOS/Sample")
        (self.app / "Info.plist").rename(contents / "Info.plist")
        ext = contents / "PlugIns/Widget.appex/Contents"
        ext.mkdir(parents=True)
        (ext / "Info.plist").write_bytes(plistlib.dumps({"NSCameraUsageDescription": ""}))
        report = self.invoke(0, AUDIT, self.app)
        self.assertTrue(any("Widget.appex" in i["file"] for i in report["findings"]))


class AnalyticsVerification(LocalEvidence):
    def setUp(self):
        super().setUp()
        self.inventory = self.root / "inventory.json"
        self.directory = self.root / "segments"
        self.directory.mkdir()
        self.entries = []
        for i in range(2):
            self.segment(i, gzip.compress(b"Name\tCount\nsensitive-example\t3\n"))

    def segment(self, index, data):
        filename = f"part{index}.tsv.gz"
        (self.directory / filename).write_bytes(data)
        self.entries[index:index + 1] = [dict(id=str(index), file=filename, sizeInBytes=len(data),
                                               checksum=hashlib.md5(data, usedforsecurity=False).hexdigest())]

    def verify(self, code=1):
        self.inventory.write_text(json.dumps({"instance": "1", "segments": self.entries}), encoding="utf-8")
        return self.invoke(code, VERIFY, self.inventory, self.directory)

    def test_complete_compressed_instance(self):
        self.assertEqual(self.verify(0), {"result": "verified", "segments": 2, "rows": 2})

    def test_missing_and_unexpected_files(self):
        (self.directory / "another").touch()
        self.assertEqual(self.verify()["result"], "incomplete")
        (self.directory / "another").unlink()
        (self.directory / self.entries[0]["file"]).unlink()
        self.assertEqual(self.verify()["result"], "incomplete")

    def test_size_and_digest_checked_independently(self):
        self.entries[1]["sizeInBytes"] += 1
        self.assertEqual(self.verify()["result"], "mismatch")
        self.entries[1]["sizeInBytes"] -= 1
        self.entries[1]["checksum"] = "0" * 32
        self.assertEqual(self.verify()["segmentIndex"], 1)

    def test_malformed_inventory(self):
        original = self.entries[1].copy()
        for change in ({"file": "../part1"}, {"id": "0"}, {"file": "part0.tsv.gz"},
                       {"url": "sensitive-example"}, {"checksum": None}):
            self.entries[1] = {**original, **change}
            self.assertEqual(self.verify()["result"], "invalid-input")
        self.entries.clear()
        self.verify()

    def test_valid_digest_cannot_mask_bad_content(self):
        self.segment(1, b"not gzip")
        self.verify()
        self.segment(1, gzip.compress(b"Name\tCount\ninvalid\n"))
        self.assertEqual(self.verify()["result"], "invalid-row")
        self.segment(1, gzip.compress(b"Name\tOther\n"))
        self.assertEqual(self.verify()["result"], "schema-mismatch")
