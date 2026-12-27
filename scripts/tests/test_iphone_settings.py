"""Exercise the Developer reader without signing, xcrun or a phone."""
import contextlib
import io
import json
import os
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
                  patch.object(reader["scope"], "locked", return_value=contextlib.nullcontext(
                      SimpleNamespace(runner=None, path=self.folder / "none"))),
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

    def test_scoped_xcode_environment_is_per_action_for_both_run_formats(self):
        products = self.folder / "dd/Build/Products"
        products.mkdir(parents=True)
        path = products / "Inspect.xctestrun"
        target = {"BlueprintName": "Inspect", "EnvironmentVariables": {"KEEP": "1"}}
        for plan in ({"Inspect": target, "__xctestrun_metadata__": {"FormatVersion": 1}},
                     {"TestConfigurations": [{"TestTargets": [target]}]}):
            path.write_bytes(plistlib.dumps(plan))
            for restoring in (False, True):
                goal = "off" if restoring else "on"
                generated = reader["configuration"](self.folder, "fps", goal, restoring)
                configured = plistlib.loads(generated.read_bytes())
                modified = (configured["Inspect"] if "Inspect" in plan
                            else configured["TestConfigurations"][0]["TestTargets"][0])
                self.assertEqual(modified["EnvironmentVariables"], dict(
                    KEEP="1", BSA_CONTROL="fps", BSA_GOAL=goal, BSA_PHASE="restore" if restoring else "apply"))
                self.assertEqual(plistlib.loads(path.read_bytes()), plan)
        path.write_bytes(plistlib.dumps({"Other": {"BlueprintName": "Other"}}))
        with self.assertRaises(RuntimeError):
            reader["configuration"](self.folder, "fps", "off", True)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups and locks")
    def test_child_receives_phone_and_preserves_args_directory_and_exit_code(self):
        scope = reader["scope"]
        script = ("import os, sys; assert os.environ['BSA_DEVICE_UDID'] == 'test'; "
                  "assert os.getcwd() == sys.argv[1] and sys.argv[2] == 'a b'; sys.exit(17)")
        command = [sys.executable, "-c", script, str(Path.cwd()), "a b"]
        self.assertEqual(scope.run_test(command, "test", lambda: False), 17)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups and locks")
    def test_drift_before_tap_is_not_rolled_back(self):
        scope = reader["scope"]
        with patch.object(Path, "home", return_value=self.folder), scope.locked("phone") as journal:
            journal.runner = "local.settings.inspector.uabcdef123456.xctrunner"

            def drift(*_):
                reader["run_checked"](self.folder, [sys.executable, "-c",
                    "print('PREF_CHANGED_BEFORE_TAP'); raise SystemExit(1)"], 10)

            with self.assertRaises(scope.NotApplied):
                journal.apply({"fps": "on"}, {"fps": "off"}, drift, lambda: False)
            journal.restore(lambda *_: self.fail("Touched a concurrent edit."))
            journal.finish()

    def test_stale_runner_requires_matching_bundle_and_process_path(self):
        check = reader["check_access"]
        runner = "local.settings.inspector.uabcdef123456.xctrunner"
        executable = "/apps/owned/Inspect-Runner.app/Inspect-Runner"
        for source in ("/apps/other", "/apps/owned"):
            active = [{"executable": executable}]

            def query(_, *args):
                if args[1] == "uninstall":
                    self.assertEqual(args[-1], runner)
                    active.clear()
                    return {}
                return {"passcodeRequired": False, "unlockedSinceBoot": True,
                        "runningProcesses": active, "apps": [{
                            "url": f"file://{source}/Inspect-Runner.app/",
                            "bundleIdentifier": runner, "builtByDeveloper": True}]}

            with patch.dict(check.__globals__, device_query=query):
                if source == "/apps/other":
                    with self.assertRaisesRegex(RuntimeError, "Another test runner"):
                        check(self.folder, "phone", runner)
                    self.assertTrue(active)
                else:
                    check(self.folder, "phone", runner)
                    self.assertFalse(active)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups and signals")
    def test_worker_crash_retries_recovery_without_repeating_the_command(self):
        main = reader["main"]
        original = ["--device", "phone", "--temporary", "fps", "--", "test", "--arg"]
        with (patch.object(sys, "argv", ["reader", *original]),
              patch.dict(os.environ, BSA_SETTINGS_PARENT=""),
              patch.object(reader["shutil"], "which", return_value="tool"),
              patch.object(reader["signal"], "signal"),
              patch.object(reader["scope"], "supervise", side_effect=[-9, 0]) as launch,
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(main(), 137)
        self.assertEqual([call.args[1] for call in launch.call_args_list],
                         [original, ["--device", "phone", "--recover"]])

    @unittest.skipUnless(os.name == "posix", "POSIX process groups and signals")
    def test_supervisor_stops_the_test_if_its_worker_dies(self):
        scope = reader["scope"]
        script = self.folder / "worker.py"
        script.write_text("""import os, signal, sys, time
from pathlib import Path
import runpy

if sys.argv[1] == "test":
    assert "BSA_SETTINGS_GROUP_FD" not in os.environ
    def stopped(*_):
        Path(__file__).with_suffix(".stopped").touch()
        sys.exit(0)
    signal.signal(signal.SIGTERM, stopped)
    Path(__file__).with_suffix(".ready").touch()
    time.sleep(15)
else:
    def cancel():
        if Path(__file__).with_suffix(".ready").exists():
            os.kill(os.getpid(), signal.SIGKILL)
        return False
    scope = runpy.run_path(sys.argv[1])
    scope["run_test"]([sys.executable, "-B", __file__, "test"], "phone", cancel)
""")
        self.assertEqual(scope.supervise(script, [scope.__file__]), -9)
        self.assertTrue(script.with_suffix(".stopped").exists())
