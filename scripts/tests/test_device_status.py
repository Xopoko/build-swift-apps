"""Offline checks for device_status.py. A fake runner replaces xcrun devicectl."""

import contextlib
import io
import json
from pathlib import Path
import plistlib
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch


HELPER = Path(__file__).resolve().parents[2] / "skills/ios-device-debugger/scripts/device_status.py"
helper = runpy.run_path(str(HELPER))
APP = "file:///private/var/containers/Bundle/Application/0000-SYNTH/Sample%20App.app/"
UDID = "00000000-0000000000000001"
TEMP = TemporaryDirectory(prefix="device status ")
BINARY = Path(TEMP.name) / "devicectl"
BINARY.write_bytes(b"\xcf\xfa\xed\xfe synthetic executable")


def tearDownModule():
    TEMP.cleanup()


def device(name="Test Phone", udid=UDID, reality="physical", platform="iOS",
           pairing="paired", state="connected", mode="enabled", legacy=False):
    if legacy:
        return {"identifier": f"core-{udid}",
                "hardwareProperties": {"udid": udid, "reality": reality, "platform": platform},
                "deviceProperties": {"name": name, "osVersionNumber": "27.2", "developerModeStatus": mode},
                "connectionProperties": {"pairingState": pairing, "tunnelState": state}}
    return {"identifier": f"core-{udid}", "properties": {
        "hardware": {"udid": udid, "reality": reality, "platform": platform, "marketingName": "iPhone"},
        "software": {"osVersionNumber": {"stringValue": "27.2"}, "developerModeStatus": mode},
        "state": {"name": name},
        "connection": {"pairingState": pairing, "state": state, "transportType": "wired"}}}


def ok(result):
    return {"info": {"outcome": "success", "jsonVersion": 5}, "result": result}


def error(code, message):
    return {"info": {"outcome": "failed"}, "error": {
        "domain": "com.apple.dt.CoreDeviceError", "code": code,
        "userInfo": {"NSLocalizedDescription": {"string": message}}}}


class Fake:
    """Answer each devicectl query with a synthetic JSON document or an exception."""

    def __init__(self, devices, lock=None, apps=None, processes=None):
        self.answers = {
            "devices": ok({"devices": devices}),
            "lockState": lock or ok({"passcodeRequired": False, "unlockedSinceBoot": True}),
            "apps": apps or ok({"apps": [{"bundleIdentifier": "com.example.sample", "version": "2.1",
                                          "bundleVersion": "42", "url": APP}]}),
            "processes": processes or ok({"runningProcesses": [
                {"processIdentifier": 1, "executable": "file:///sbin/launchd"},
                {"processIdentifier": 812, "executable": APP.replace("/private", "") + "Sample%20App"},
                {"processIdentifier": 813, "executable": APP + "PlugIns/Widget.appex/Widget"}]}),
        }
        self.calls = []
        self.preflight = []
        self.tool = BINARY

    def __call__(self, args, **kwargs):
        if args == ["xcrun", "-f", "devicectl"]:
            self.preflight.append(kwargs)
            return subprocess.CompletedProcess(args, 0, f"{self.tool}\n".encode(), b"")
        self.calls.append(args)
        self.kwargs = kwargs
        self.assertions(args)
        answer = self.answers[self.command(args)[-1]]
        if isinstance(answer, BaseException):
            raise answer
        code = 0
        if isinstance(answer, tuple):
            code, answer = answer
        elif isinstance(answer, dict) and answer.get("info", {}).get("outcome") == "failed":
            code = 1
        if answer is not None:
            Path(args[args.index("--json-output") + 1]).write_text(
                answer if isinstance(answer, str) else json.dumps(answer), encoding="utf-8")
        return subprocess.CompletedProcess(args, code)

    @staticmethod
    def command(args):
        return tuple(args[2:4] if args[2] == "list" else args[2:5])

    def assertions(self, args):
        command = self.command(args)
        assert args[:2] == ["xcrun", "devicectl"], args
        assert command in helper["READ_ONLY"], command
        assert {"--timeout", "--json-output"} <= set(args), args


class DeviceStatusTests(unittest.TestCase):
    def invoke(self, fake, *args, expected=0):
        output = io.StringIO()
        with patch.object(subprocess, "run", side_effect=fake), contextlib.redirect_stdout(output):
            code = helper["main"](list(args))
        self.assertLess(len(output.getvalue()), 6000)
        report = json.loads(output.getvalue())
        self.assertEqual(code, expected, report)
        return report

    def codes(self, report):
        return [item["code"] for item in report["issues"]]

    def test_ready_app_reports_version_and_running_processes(self):
        fake = Fake([device(), device("Simulator", "SIM", reality="simulated")])
        report = self.invoke(fake, "--bundle-id", "com.example.sample", "--version", "2.1",
                             "--build", "42", "--running")
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["device"]["udid"], UDID)
        self.assertEqual(report["device"]["os"], "27.2")
        self.assertEqual(report["app"]["processes"], [{"pid": 812, "kind": "app"},
                                                      {"pid": 813, "kind": "embedded"}])
        self.assertTrue(report["app"]["running"])
        self.assertEqual(len(fake.calls), 4)
        apps = fake.calls[2]
        self.assertEqual(apps[apps.index("--device") + 1], f"core-{UDID}")
        self.assertIn("--include-default-apps", apps)
        self.assertEqual(fake.kwargs["stdout"], subprocess.DEVNULL)

    def test_selects_the_physical_device_after_a_simulator_and_watch(self):
        fake = Fake([device("Sim", "SIM", reality="simulated"), device("Watch", "W", platform="watchOS"),
                     device("Phone", "P")])
        report = self.invoke(fake)
        self.assertEqual(report["device"]["udid"], "P")
        lock = fake.calls[1]
        self.assertEqual(lock[lock.index("--device") + 1], "core-P")

    def test_unknown_pairing_connection_or_developer_mode_is_not_ready(self):
        raw = device()
        del raw["properties"]["connection"]
        del raw["properties"]["software"]["developerModeStatus"]
        report = self.invoke(Fake([raw]), expected=1)
        self.assertEqual(report["status"], "inconclusive")
        self.assertEqual(self.codes(report), ["state_unknown"])
        self.assertEqual(report["issues"][0]["fields"], ["pairing", "connection", "developer_mode"])

    def test_devicectl_failure_near_the_deadline_is_not_a_timeout(self):
        class Clock:
            values = iter([0, 4.5])
            def monotonic(self):
                return next(self.values, 4.9)
        fake = Fake([device()])
        with patch.dict(helper["query"].__globals__, time=Clock()):
            fake.answers["devices"] = error(1, "Synthetic failure")
            report = self.invoke(fake, "--timeout", "5", expected=3)
        self.assertEqual(self.codes(report), ["query_failed"])
        self.assertEqual(report["issues"][0]["error"]["message"], "Synthetic failure")

    def test_coredevice_mismatch_stops_before_devicectl_runs(self):
        wrapper = Path(TEMP.name) / "wrapper"
        wrapper.write_bytes(b'#!/bin/zsh\nEXPECTED_VERSION="651.32"\nexec devicectl "$@"\n')
        info = Path(TEMP.name) / "Info.plist"
        for installed, expected in (("650.1", 1), (None, 1), ("651.32", 0)):
            with self.subTest(installed=installed):
                if installed:
                    info.write_bytes(plistlib.dumps({"CFBundleVersion": installed}))
                elif info.exists():
                    info.unlink()
                fake = Fake([device()])
                fake.tool = wrapper
                with patch.dict(helper["query"].__globals__, COREDEVICE_INFO=info):
                    report = self.invoke(fake, expected=expected)
                if expected:
                    self.assertEqual(self.codes(report), ["coredevice_setup"])
                    self.assertEqual(report["coredevice"]["expected"], "651.32")
                    self.assertEqual(fake.calls, [])
                else:
                    self.assertEqual(report["status"], "ready")
                self.assertEqual(len(fake.preflight), 1)

    def test_legacy_fields_and_exact_name_select_one_device(self):
        fake = Fake([device("Lab Phone", "A", legacy=True), device("Lab Phone 2", "B", legacy=True)])
        report = self.invoke(fake, "--device", "Lab Phone")
        self.assertEqual(report["device"]["udid"], "A")
        self.assertEqual(len(fake.calls), 2)

    def test_identifier_match_ignores_case(self):
        report = self.invoke(Fake([device(udid="00008101-000A")]), "--device", "00008101-000a")
        self.assertEqual(report["status"], "ready")

    def test_several_devices_are_ambiguous_without_queries(self):
        fake = Fake([device("One", "A"), device("Two", "B", platform="iPadOS")])
        report = self.invoke(fake, expected=1)
        self.assertEqual(self.codes(report), ["device_ambiguous"])
        self.assertEqual(report["candidate_count"], 2)
        self.assertEqual(len(fake.calls), 1)

    def test_duplicate_names_stay_ambiguous(self):
        report = self.invoke(Fake([device("Same", "A"), device("Same", "B")]), "--device", "Same", expected=1)
        self.assertEqual(self.codes(report), ["device_ambiguous"])

    def test_simulators_and_other_platforms_never_match(self):
        fake = Fake([device("Sim", "S", reality="simulated"), device("Watch", "W", platform="watchOS")])
        report = self.invoke(fake, "--device", "S", expected=1)
        self.assertEqual(self.codes(report), ["device_not_found"])

    def test_incomplete_legacy_metadata_is_inconclusive(self):
        raw = device("Old Phone", "L", legacy=True)
        del raw["hardwareProperties"]["reality"]
        for args in ([], ["--device", "L"]):
            fake = Fake([raw])
            report = self.invoke(fake, *args, expected=1)
            self.assertEqual(report["status"], "inconclusive")
            self.assertEqual(self.codes(report), ["metadata_incomplete"])
            self.assertIn("device info details", report["issues"][0]["action"])
            self.assertNotIn("reality", report["candidates"][0])
            self.assertEqual(len(fake.calls), 1)
        # A definite physical device does not hide an unknown one.
        report = self.invoke(Fake([device(), raw]), expected=1)
        self.assertEqual((report["status"], report["candidate_count"]), ("inconclusive", 2))

    def test_device_values_stay_single_arguments(self):
        fake = Fake([device(udid="A; rm -rf x")])
        self.invoke(fake, "--device", "a; RM -rf x", "--bundle-id", "com.example.sample")
        for call in fake.calls[1:]:
            self.assertEqual(call[call.index("--device") + 1], "core-A; rm -rf x")
        self.assertNotIn("shell", fake.kwargs)
        raw = device()
        raw["identifier"] = "--kill"
        del raw["properties"]["hardware"]["udid"]
        fake = Fake([raw])
        report = self.invoke(fake, expected=3)
        self.assertEqual(self.codes(report), ["unexpected_json"])
        self.assertEqual(len(fake.calls), 1)

    def test_unavailable_or_unpaired_devices_stop_before_device_queries(self):
        for state, code in (({"state": "unavailable"}, "device_unavailable"),
                            ({"pairing": "unpaired"}, "device_unpaired")):
            fake = Fake([device(**state)])
            report = self.invoke(fake, expected=1)
            self.assertEqual(self.codes(report), [code])
            self.assertEqual(len(fake.calls), 1)

    def test_locked_device_and_disabled_developer_mode_need_action(self):
        lock = ok({"passcodeRequired": True, "unlockedSinceBoot": True})
        report = self.invoke(Fake([device(mode="disabled")], lock=lock), expected=1)
        self.assertEqual(self.codes(report), ["developer_mode_off", "locked"])
        self.assertTrue(report["lock"]["passcode_required"])

    def test_unsupported_lock_query_is_unknown_not_unlocked(self):
        lock = error(1001, "The capability is not supported by this device.")
        report = self.invoke(Fake([device()], lock=lock), expected=3)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["issues"][0]["code"], "lock_unknown")
        self.assertEqual(report["issues"][0]["error"]["code"], "1001")

    def test_missing_app_and_version_mismatch(self):
        empty = ok({"apps": [{"bundleIdentifier": "com.example.other"}]})
        report = self.invoke(Fake([device()], apps=empty), "--bundle-id", "com.example.sample", expected=1)
        self.assertEqual(self.codes(report), ["app_missing"])
        self.assertFalse(report["app"]["installed"])
        report = self.invoke(Fake([device()]), "--bundle-id", "com.example.sample",
                             "--version", "2.2", "--build", "42", expected=1)
        self.assertEqual(self.codes(report), ["version_mismatch"])

    def test_extension_alone_is_not_a_running_app(self):
        processes = ok({"runningProcesses": [{"processIdentifier": 9, "executable": APP + "PlugIns/W.appex/W"}]})
        report = self.invoke(Fake([device()], processes=processes),
                             "--bundle-id", "com.example.sample", "--running", expected=1)
        self.assertEqual(self.codes(report), ["not_running"])
        self.assertFalse(report["app"]["running"])

    def test_timeout_is_reported_without_a_later_query(self):
        fake = Fake([device()], lock=subprocess.TimeoutExpired(["xcrun"], 5))
        report = self.invoke(fake, "--bundle-id", "com.example.sample", expected=3)
        self.assertEqual(self.codes(report), ["timeout"])
        self.assertEqual(len(fake.calls), 2)

    def test_child_timeout_stays_within_the_overall_budget(self):
        fake = Fake([device()])
        self.invoke(fake, "--timeout", "7")
        for call in fake.calls:
            self.assertLessEqual(int(call[call.index("--timeout") + 1]), 7)
        self.assertLessEqual(fake.kwargs["timeout"], 7)

    def test_missing_tool_and_bad_json_fail_clearly(self):
        fake = Fake([device()])
        fake.answers["devices"] = (72, None)
        report = self.invoke(fake, expected=3)
        self.assertEqual(report["issues"][0]["error"]["message"], "devicectl exited 72")
        fake = Fake([device()])
        fake.answers["devices"] = "{not json"
        self.assertEqual(self.codes(self.invoke(fake, expected=3)), ["unexpected_json"])
        fake = Fake([device()])
        fake.answers["devices"] = ok({"devices": {"unexpected": True}})
        self.assertEqual(self.codes(self.invoke(fake, expected=3)), ["unexpected_json"])
        with patch.object(subprocess, "run", side_effect=FileNotFoundError("xcrun")):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(helper["main"]([]), 3)
        self.assertEqual(json.loads(output.getvalue())["issues"][0]["code"], "query_failed")

    def test_long_or_control_text_is_clipped(self):
        report = self.invoke(Fake([device("N\x1b" + "x" * 500)]))
        self.assertTrue(report["device"]["name"].endswith("..."))
        self.assertNotIn("\x1b", report["device"]["name"])

    def test_rejects_mutating_commands_and_bad_arguments(self):
        with self.assertRaises(ValueError):
            helper["query"](("device", "install", "app"), (), 0)
        for args in (["--timeout", "2"], ["--version", "1"], ["--device", ""], ["--bundle-id", "--running"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as raised:
                helper["parse"](args)
            self.assertEqual(raised.exception.code, 2)

    def test_real_subprocess_is_stopped_at_the_deadline(self):
        script = "import time; time.sleep(30)"
        started = time.monotonic()
        with patch.dict(helper["query"].__globals__, DEVICECTL=(sys.executable, "-c", script)), \
                self.assertRaises(helper["QueryError"]) as raised:
            helper["query"](helper["LIST"], (), started + 0.5)
        self.assertEqual(raised.exception.code, "timeout")
        self.assertLess(time.monotonic() - started, 10)


if __name__ == "__main__":
    unittest.main()
