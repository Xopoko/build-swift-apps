import hashlib
import importlib.util
import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request
from zipfile import ZipFile


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "skills/appstore-release-director/scripts/appstore_preflight.py"
)


class AppStorePreflightTest(unittest.TestCase):
    def test_check_archive_and_exported_encryption_independently(self):
        app = {
            "CFBundleIdentifier": "com.example.app",
            "CFBundleShortVersionString": "1.0",
            "CFBundleVersion": "42",
            "ITSAppUsesNonExemptEncryption": False,
        }
        with tempfile.TemporaryDirectory() as temporary:
            plist = Path(temporary) / "Info.plist"
            plist.write_bytes(plistlib.dumps(app))
            ipa = Path(temporary) / "Exported.ipa"
            for value in (True, False, None):
                with self.subTest(exported_encryption=value):
                    exported = dict(app)
                    if value is None:
                        del exported["ITSAppUsesNonExemptEncryption"]
                    else:
                        exported["ITSAppUsesNonExemptEncryption"] = value
                    with ZipFile(ipa, "w") as archive:
                        archive.writestr("Payload/App.app/Info.plist", plistlib.dumps(exported, fmt=plistlib.FMT_BINARY))
                        archive.writestr("Payload/App.app/PlugIns/Widget.appex/Info.plist", plistlib.dumps({}))
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), "--app-plist", str(plist), "--ipa", str(ipa),
                         "--require-encryption-false"], capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0 if value is False else 1, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertIs(report["ok"], value is False)
                    self.assertIs(report["ipa"]["uses_non_exempt_encryption"], value)
                    self.assertEqual(report["ipa"]["sha256"], hashlib.sha256(ipa.read_bytes()).hexdigest())

    def test_legal_redirect_scheme_checked_before_following(self):
        spec = importlib.util.spec_from_file_location("preflight", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        request = Request("https://example.com/privacy")
        for allow_http, scheme, allowed in ((False, "http", False), (False, "https", True),
                                           (True, "http", True), (True, "ftp", False)):
            with self.subTest(allow_http=allow_http, scheme=scheme):
                handler = module.LegalRedirectHandler(allow_http)
                target = f"{scheme}://example.com/legal"
                if allowed:
                    redirect = handler.redirect_request(request, None, 302, "", {}, target)
                    self.assertEqual(redirect.full_url, target)
                else:
                    with self.assertRaises(ValueError):
                        handler.redirect_request(request, None, 302, "", {}, target)
        result = module.check_url("https://test:secret@example.com", 1, False)
        self.assertFalse(result["ok"])
        self.assertNotIn("secret", json.dumps(result))

    def test_export_profiles_cover_embedded_targets_without_overwrites(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "ExportOptions.plist"
            command = [
                sys.executable, str(SCRIPT.with_name("make_export_options.py")),
                "--bundle-id", "com.example.app", "--profile-name", "App Profile",
                "--team-id", "EXAMPLE", "--output", str(output),
            ]
            for invalid in ("com.example.app=Other", "com.example.app.widget", "=Name", "id="):
                with self.subTest(profile=invalid):
                    result = subprocess.run(command + ["--additional-profile", invalid], capture_output=True)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertFalse(output.exists())
            result = subprocess.run(command + [
                "--additional-profile", "com.example.app.widget=Widget Profile",
                "--additional-profile", "com.example.app.watch=Watch Profile",
            ], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            contents = output.read_bytes()
            options = plistlib.loads(contents)
            self.assertEqual(options["provisioningProfiles"], {
                "com.example.app": "App Profile", "com.example.app.widget": "Widget Profile",
                "com.example.app.watch": "Watch Profile",
            })
            self.assertIs(options["manageAppVersionAndBuildNumber"], False)
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(output.read_bytes(), contents)

    def test_ipa_must_match_archived_build(self):
        identity = {
            "CFBundleIdentifier": "com.example.app",
            "CFBundleShortVersionString": "1.0",
            "CFBundleVersion": "42",
        }
        with tempfile.TemporaryDirectory() as temporary:
            plist = Path(temporary) / "Info.plist"
            plist.write_bytes(plistlib.dumps(identity))
            ipa = Path(temporary) / "App.ipa"

            for build, should_pass in [(None, False), ("41", False), ("42", True)]:
                with self.subTest(exported_build=build):
                    if build is None:
                        ipa.write_text("not a ZIP file", encoding="utf-8")
                    else:
                        with ZipFile(ipa, "w") as archive:
                            exported = {**identity, "CFBundleVersion": build}
                            archive.writestr("Payload/App.app/Info.plist", plistlib.dumps(exported))
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), "--app-plist", str(plist), "--ipa", str(ipa)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 0 if should_pass else 1, result.stderr)
                    self.assertEqual(json.loads(result.stdout)["ok"], should_pass)


if __name__ == "__main__":
    unittest.main()
