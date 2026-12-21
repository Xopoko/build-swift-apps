"""Use synthetic simctl output. No Simulator is listed, booted or changed."""

import contextlib
import io
import json
from pathlib import Path
import plistlib
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/ios-simulator-debugger/scripts/simulator_status.py"
status = runpy.run_path(str(SCRIPT))
UDID = "11111111-2222-4333-8444-555555555555"
OTHER = "99999999-2222-4333-8444-555555555555"
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-2"
BUNDLE = "com.example.app"
MONITOR = f"Monitoring boot status for Data Migration Failed ({UDID}).\n"
READY = MONITOR + "Device already booted, nothing to do.\n"
SERVICE = "CoreSimulatorService connection became invalid.\n"
MISSING = "An error was encountered (domain=NSPOSIXErrorDomain, code=2):\nNo such file or directory\n"


def device(state="Booted", udid=UDID, **extra):
    return dict({"udid": udid, "state": state, "isAvailable": True, "name": "Private name",
                 "dataPath": "/private/data", "deviceTypeIdentifier": "example.phone"}, **extra)


def inventory(*devices, runtimes=None):
    default = [{"identifier": RUNTIME, "buildversion": "24B1", "isAvailable": True}]
    return json.dumps({"devices": {RUNTIME: list(devices)},
                       "runtimes": default if runtimes is None else runtimes})


class SimulatorStatusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.wrapper = self.root / "simctl"
        self.wrapper.write_text("#!/bin/sh\n")

    def probe(self, *results, args=()):
        """Each result is stdout, (code, stdout, stderr) or an exception."""
        pending = [str(self.wrapper), *results]
        self.calls = []

        def fake(command, **options):
            self.calls.append(command[1:])
            self.assertLessEqual(options["timeout"], 60)
            result = pending.pop(0)
            if isinstance(result, Exception):
                raise result
            code, out, err = (0, result, "") if isinstance(result, str) else result
            return subprocess.CompletedProcess(command, code, out.encode(), err.encode())

        output = io.StringIO()
        with patch.object(subprocess, "run", side_effect=fake), contextlib.redirect_stdout(output):
            code = status["main"](["--udid", UDID.lower(), *args])
        self.assertEqual(pending, [])
        self.assertNotIn("rivate", output.getvalue())
        allowed = {"list", "bootstatus", "get_app_container"}
        for call in self.calls[1:]:
            self.assertIn(call[1], allowed)
            self.assertFalse({"-b", "booted"} & set(call))
        return code, json.loads(output.getvalue())

    def check(self, code, name, *results, args=()):
        actual, report = self.probe(*results, args=args)
        self.assertEqual((actual, report["status"]), (code, name), report)
        return report

    def timeout(self, out=None, err=None):
        return subprocess.TimeoutExpired("xcrun", 1, output=out and out.encode(), stderr=err and err.encode())

    def test_ready_device_and_exact_app(self):
        bundle = self.root / "Demo.app"
        bundle.mkdir()
        info = {"CFBundleIdentifier": BUNDLE, "CFBundleVersion": "7", "CFBundleExecutable": "Demo",
                "CFBundleShortVersionString": "1.2"}
        (bundle / "Info.plist").write_bytes(plistlib.dumps(info))
        report = self.check(0, "ready", inventory(device(), device(udid=OTHER)), READY, f"{bundle}\n",
                            args=("--bundle-id", BUNDLE))
        self.assertEqual(report["app"], {"bundle": BUNDLE, "installed": True, "version": "1.2",
                                         "build": "7", "executable": "Demo"})
        self.assertEqual((report["otherBooted"], report["runtime"]["build"]), (1, "24B1"))
        self.assertEqual(self.calls[-1][2], UDID)

        info["CFBundleIdentifier"] = "com.example.other"
        (bundle / "Info.plist").write_bytes(plistlib.dumps(info))
        self.check(2, "probe-failed", inventory(device()), READY, str(bundle), args=("--bundle-id", BUNDLE))

    def test_only_a_posix_missing_result_means_app_missing(self):
        args = ("--bundle-id", BUNDLE)
        report = self.check(1, "app-missing", inventory(device()), READY, (2, "", MISSING), args=args)
        self.assertEqual(report["app"], {"bundle": BUNDLE, "installed": False})
        changed = "An error was encountered (domain=com.apple.CoreSimulator.SimError, code=405):\nShutdown\n"
        report = self.check(2, "probe-failed", inventory(device()), READY, (149, "", changed), args=args)
        self.assertNotIn("app", report)

    def test_stopped_or_changing_device_is_not_probed(self):
        self.check(1, "shutdown", inventory(device("Shutdown")), args=("--bundle-id", BUNDLE))
        for state in ("Creating", "Shutting Down"):
            self.check(1, "transition", inventory(device(state)))
        self.check(2, "probe-failed", inventory(device("Unexpected")))

    def test_boot_progress_and_failures(self):
        line = "[2026-01-01] Status=2, isTerminal=NO, Elapsed=00:05.\n"
        migration = MONITOR + line + "\tWaiting on Data Migration\n"
        cases = [(1, "migrating", self.timeout(migration)),
                 (1, "booting", self.timeout(MONITOR + line)),
                 (1, "shutdown", self.timeout("Device is shutdown or shutting down. Waiting for boot to begin...")),
                 (1, "boot-failed", MONITOR + "\tData Migration Failed\n\tFinished\n"),
                 (1, "boot-failed", (1, "Device boot failed\n", "")),
                 (0, "ready", migration + "\tFinished\n"),
                 (2, "timeout", self.timeout()),
                 (2, "timeout", self.timeout(MONITOR)),
                 (2, "probe-failed", MONITOR),
                 (2, "service-unavailable", self.timeout(err=SERVICE))]
        for code, name, result in cases:
            with self.subTest(name=name, result=result):
                self.check(code, name, inventory(device("Booting")), result)

    def test_runtime_and_identity(self):
        self.check(1, "device-missing", inventory(device(udid=OTHER)))
        self.check(2, "ambiguous", inventory(device(), device("Shutdown")))
        entry = {"identifier": RUNTIME, "isAvailable": True}
        self.check(2, "ambiguous", inventory(device(), runtimes=[entry, entry]))
        self.check(1, "runtime-unavailable", inventory(device(), runtimes=[]))
        self.check(1, "runtime-unavailable", inventory(device(), runtimes=[dict(entry, isAvailable=False)]))
        report = self.check(1, "runtime-unavailable",
                            inventory(device("Shutdown", isAvailable=False, availabilityError="runtime missing")))
        self.assertEqual(report["detail"], "runtime missing")

    def test_host_failures_stay_unknown(self):
        cases = [("service-unavailable", (1, "", SERVICE)),
                 ("access-denied", (1, "", "Operation not permitted\n")),
                 ("timeout", self.timeout()),
                 ("tool-unavailable", FileNotFoundError("xcrun")),
                 ("probe-failed", (1, "", "Other failure\n")),
                 ("probe-failed", "not json"), ("probe-failed", "[]"), ("probe-failed", "{}")]
        for name, result in cases:
            with self.subTest(name=name, result=result):
                self.check(2, name, result)

    def test_outdated_service_stops_before_simctl(self):
        self.wrapper.write_text('EXPECTED_VERSION="1174.21"\n')
        core = self.root / "Info.plist"
        found = subprocess.CompletedProcess([], 0, str(self.wrapper).encode(), b"")
        for installed, stale in ((None, True), ("1174.9", True), ("1174.21.0", False), ("1200", False)):
            if installed:
                core.write_bytes(plistlib.dumps({"CFBundleVersion": installed}))
            with self.subTest(installed=installed), patch.object(subprocess, "run", return_value=found) as run:
                if stale:
                    with self.assertRaises(status["Unknown"]) as caught:
                        status["preflight"](1, core)
                    self.assertEqual(caught.exception.status, "setup-required")
                else:
                    status["preflight"](1, core)
                self.assertEqual(run.call_args.args[0], ["xcrun", "--find", "simctl"])

    def test_rejects_aliases_and_unbounded_probes(self):
        for args in (["--udid", "booted"], [], ["--udid", UDID, "--timeout", "0"],
                     ["--udid", UDID, "--timeout", "nan"], ["--udid", UDID, "--timeout", "61"],
                     ["--udid", UDID, "--bundle-id=--help"]):
            with self.subTest(args=args), patch.object(subprocess, "run") as run, \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                status["main"](args)
            self.assertEqual(caught.exception.code, 2)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
