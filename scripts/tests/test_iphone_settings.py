"""Exercise the Developer reader without signing, xcrun or a phone."""
import contextlib
import io
import json
from pathlib import Path
import plistlib
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
reader = runpy.run_path(str(ROOT / "skills/iphone-developer-settings/scripts/read_settings.py"))
probe = runpy.run_path(str(ROOT / "skills/ios-device-debugger/scripts/device_status.py"))


class DeveloperSettings(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)

    def test_device_selection_rejects_ambiguity_and_non_network_devices(self):
        phone = {"hardwareProperties": {"marketingName": "iPhone Test", "udid": "test", "reality": "physical"},
                 "connectionProperties": {"pairingState": "paired", "transportType": "localNetwork"},
                 "deviceProperties": {"developerModeStatus": "enabled"}}
        select = reader["select_phone"]
        with patch.dict(select.__globals__, device_query=lambda *_: {"devices": [phone, phone]}):
            with self.assertRaisesRegex(RuntimeError, "one physical"):
                select(self.folder, "iPhone Test", probe["describe"])
        phone["connectionProperties"]["transportType"] = "wired"
        with patch.dict(select.__globals__, device_query=lambda *_: {"devices": [phone]}):
            with self.assertRaisesRegex(RuntimeError, "localNetwork"):
                select(self.folder, "test", probe["describe"])

    def test_locked_or_busy_phone_stops_before_a_run(self):
        check = reader["check_access"]
        for locked in [True, False]:
            def query(_, *args):
                if args[2] == "lockState":
                    return {"passcodeRequired": locked, "unlockedSinceBoot": True}
                return {"runningProcesses": [{"executable": "Another-Runner"}]}
            with patch.dict(check.__globals__, device_query=query):
                with self.assertRaisesRegex(RuntimeError, "Unlock" if locked else "Another"):
                    check(self.folder, "test")

    def test_catalog_distinguishes_switches_and_actions(self):
        names = reader["prepare"](self.folder, "TEST", "example.reader", ["NLC"])
        paths = (self.folder / "Source/Paths.swift").read_text().splitlines()
        switches = json.loads(next(line.split(" = ")[1] for line in paths if line.startswith("let switchIDs:")))
        self.assertIn("ALLOW_HTTP_SERVICES", switches)
        self.assertNotIn("APP_CLIPS_CLEAR_CACHES", switches)
        self.assertEqual(names["APP_CLIPS_DIAGNOSTICS"], names["UNIVERSAL_LINKS_DIAGNOSTICS"])
        self.assertFalse(set(reader["PAGES"]) & (set(switches) | {"RESET_MEDIA_SERVICES", "THROUGHPUT_TEST"}))

    def test_error_reports_the_panel_instead_of_the_first_data_row(self):
        failed = ("print('PREF_ROW|root|NLC|off|END'); print('PREF_PANEL NLC'); "
                  "print('private-data PREF_WRONG_PAGE'); raise SystemExit(1)")
        with self.assertRaisesRegex(RuntimeError, r"in NLC: PREF_WRONG_PAGE$") as caught:
            reader["run_checked"](self.folder, [sys.executable, "-c", failed], 10)
        self.assertNotIn("private-data", str(caught.exception))

    def test_runner_ownership_and_completion(self):
        inspect = reader["inspect"]
        args = SimpleNamespace(device="test", page=["NLC"], check=False)
        runner = "local.settings.inspector.uabcdef123456.xctrunner"
        result = ("PREF_ROW|root|NLC|off|END\nPREF_ROW|NLC|page|opened|END\n"
                  "PREF_ROW|NLC|selected|100% Loss|END\n")
        for existing, complete in [(True, False), (False, False), (False, True)]:
            installed = {"unrelated"}
            if existing:
                installed.add(runner)

            def query(_, *cmd):
                if cmd[1] == "uninstall":
                    installed.remove(cmd[-1])
                return {"apps": [{"bundleIdentifier": bundle} for bundle in installed]}

            def execute(folder, command, timeout):
                if command[-1] == "build-for-testing":
                    path = folder / "dd/Build/Products/Debug-iphoneos/Inspect-Runner.app/Info.plist"
                    path.parent.mkdir(parents=True)
                    path.write_bytes(plistlib.dumps({"CFBundleIdentifier": runner}))
                if command[-1] == "test-without-building":
                    self.assertNotIn(runner, installed)
                    installed.add(runner)
                    return result + ("PREF_COMPLETE\n" if complete else "") + "** TEST EXECUTE SUCCEEDED **\n"

            output = io.StringIO()
            with (tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(output),
                  patch.object(runpy, "run_path", return_value={"coredevice_mismatch": lambda _: None,
                                                                "describe": probe["describe"]}),
                  patch.dict(inspect.__globals__, select_phone=lambda *_: "test", check_access=lambda *_: None,
                             local_team=lambda _: "TEST", run_checked=execute, device_query=query,
                             uuid=SimpleNamespace(uuid4=lambda: SimpleNamespace(hex="abcdef123456")))):
                if complete:
                    inspect(Path(temp), args)
                    self.assertIn("Network Link Conditioner: off", output.getvalue())
                    self.assertIn("selected: 100% Loss", output.getvalue())
                else:
                    with self.assertRaisesRegex(RuntimeError, "already present" if existing else "completion"):
                        inspect(Path(temp), args)
            self.assertEqual(installed, {"unrelated", runner} if existing else {"unrelated"})
