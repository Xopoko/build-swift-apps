#!/usr/bin/env python3
"""Inspect one physical iPhone or iPad with read-only devicectl queries.

Print a bounded JSON summary. Never pair, install, launch, terminate or copy.
Queries can open a CoreDevice connection to an already paired device.

Exit codes: 0 ready, 1 action needed or inconclusive, 2 usage, 3 inspection failed.
"""

import argparse
import json
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile
import time
from urllib.parse import unquote, urlsplit


DEVICECTL = ("xcrun", "devicectl")
LIST = ("list", "devices")
LOCK = ("device", "info", "lockState")
APPS = ("device", "info", "apps")
PROCESSES = ("device", "info", "processes")
READ_ONLY = {LIST, LOCK, APPS, PROCESSES}
MAX_JSON = 16 * 1024 * 1024
MAX_ITEMS = 10
COREDEVICE_INFO = Path("/Library/Developer/PrivateFrameworks/CoreDevice.framework/Versions/A/Resources/Info.plist")
EXPECTED = re.compile(rb'^EXPECTED_VERSION="([^"\n]+)"', re.M)
UNKNOWN = {"metadata_incomplete", "state_unknown", "lock_unknown"}
PLATFORMS = ("iOS", "iPadOS")

ACTIONS = {
    "app_missing": "Check the bundle ID or install the requested build.",
    "app_unknown": "Inspect the failed app query. Do not assume the app is missing.",
    "build_mismatch": "Compare the artifact and installed build before launching again.",
    "coredevice_setup": "The devicectl wrapper would install CoreDevice for this Xcode. With approval run xcodebuild -runFirstLaunch, then rerun.",
    "developer_mode_off": "Ask the owner to enable Developer Mode in Settings > Privacy & Security.",
    "device_ambiguous": "Pass --device with one identifier from candidates.",
    "device_not_found": "Check the identifier, cable or network and Device Hub. Only physical iOS and iPadOS devices match.",
    "device_unavailable": "Wake and unlock the device, then reconnect it by cable or the same network.",
    "device_unpaired": "Ask the owner to pair and trust this Mac in Device Hub.",
    "lock_unknown": "Check the device screen. Do not assume it is unlocked.",
    "locked": "Ask the owner to unlock the device and keep it awake.",
    "not_running": "Launch only if requested, then check crash evidence if it exits.",
    "process_unknown": "Inspect the failed process query. Do not assume the app stopped.",
    "query_failed": "Check the error, selected Xcode and xcrun devicectl --version.",
    "metadata_incomplete": "Run xcrun devicectl device info details --device ID --json-output FILE and check properties.hardware reality and platform.",
    "state_unknown": "Check the listed fields in Device Hub or devicectl device info details before relying on the device.",
    "timeout": "Check the connection and lock state before one retry with a longer --timeout.",
    "unexpected_json": "Check the installed devicectl JSON output before relying on this helper.",
    "version_mismatch": "Compare the artifact and installed version before launching again.",
}


class QueryError(Exception):
    def __init__(self, code, step, detail=None):
        super().__init__(code)
        self.code, self.step, self.detail = code, step, detail


def text(value, limit=160):
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        return None
    value = str(value)
    clipped = "".join(c if c.isprintable() else " " for c in value[:limit])
    return clipped + ("..." if len(value) > limit else "")


def mapping(value):
    return value if isinstance(value, dict) else {}


def failure(data):
    error = mapping(data.get("error"))
    description = mapping(mapping(error.get("userInfo")).get("NSLocalizedDescription")).get("string")
    detail = {"domain": text(error.get("domain")), "code": text(error.get("code")),
              "message": text(description, 240)}
    return {key: value for key, value in detail.items() if value is not None}


def query(command, options, deadline):
    """Run one allowed query and return its JSON result within the shared deadline."""
    if command not in READ_ONLY:
        raise ValueError(f"Not a read-only query: {command}")
    step = command[-1]
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise QueryError("timeout", step)
    with tempfile.TemporaryDirectory(prefix="device-status-") as folder:
        output = Path(folder) / "result.json"
        # devicectl promises stable JSON only through --json-output.
        args = [*DEVICECTL, *command, *options, "--quiet",
                "--timeout", str(max(1, int(remaining))), "--json-output", str(output)]
        try:
            run = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=remaining, check=False)
        except subprocess.TimeoutExpired:
            raise QueryError("timeout", step) from None
        except OSError as error:
            raise QueryError("query_failed", step, {"message": type(error).__name__}) from None
        try:
            with output.open("rb") as stream:
                raw = stream.read(MAX_JSON + 1)
        except OSError:
            raw = b""
    if len(raw) > MAX_JSON:
        raise QueryError("unexpected_json", step, {"message": "JSON output exceeds 16 MiB"})
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        data = None
    if run.returncode or mapping(mapping(data).get("info")).get("outcome") == "failed":
        # Only the helper's own deadline is labeled a timeout. devicectl errors keep their detail.
        detail = failure(mapping(data)) or {"message": f"devicectl exited {run.returncode}"}
        raise QueryError("query_failed", step, detail)
    if not isinstance(mapping(data).get("result"), dict):
        raise QueryError("unexpected_json", step)
    return data["result"]


def coredevice_mismatch(deadline):
    """Detect a wrapper that would run Xcode first-launch setup, without running devicectl."""
    try:
        found = subprocess.run([DEVICECTL[0], "-f", DEVICECTL[1]], stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=max(0.1, deadline - time.monotonic()),
                               check=False)
    except subprocess.TimeoutExpired:
        raise QueryError("timeout", "preflight") from None
    except OSError as error:
        raise QueryError("query_failed", "preflight", {"message": type(error).__name__}) from None
    path = found.stdout.decode("utf-8", "replace").strip()
    if found.returncode or not path:
        raise QueryError("query_failed", "preflight", {"message": "xcrun cannot find devicectl"})
    try:
        with open(path, "rb") as stream:
            head = stream.read(65536)
    except OSError:
        raise QueryError("query_failed", "preflight", {"message": "devicectl is unreadable"}) from None
    expected = EXPECTED.search(head) if head.startswith(b"#!") else None
    if not expected:
        return None  # A plain executable performs no version-triggered setup.
    try:
        with COREDEVICE_INFO.open("rb") as stream:
            current = plistlib.load(stream).get("CFBundleVersion")
    except (OSError, ValueError, plistlib.InvalidFileException):
        current = None
    wanted = expected[1].decode("utf-8", "replace")
    return None if current == wanted else {"expected": text(wanted), "installed": text(current)}


def rows(result, key, step):
    value = result.get(key)
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise QueryError("unexpected_json", step, {"message": f"Expected an array named {key}"})
    return value


def describe(raw):
    """Read current property groups first, then the deprecated groups older Xcodes emit."""
    groups = mapping(raw.get("properties"))
    hardware = [mapping(groups.get("hardware")), mapping(raw.get("hardwareProperties"))]
    software = [mapping(groups.get("software")), mapping(groups.get("state")),
                mapping(raw.get("deviceProperties"))]
    connection = [mapping(groups.get("connection")), mapping(raw.get("connectionProperties"))]

    def first(sources, *keys):
        for source in sources:
            for key in keys:
                value = source.get(key)
                value = value.get("stringValue") if isinstance(value, dict) else value
                if value is not None and not isinstance(value, (dict, list)):
                    return value
        return None

    return {
        "identifier": text(raw.get("identifier")),
        "udid": text(first(hardware, "udid")),
        "ecid": text(first(hardware, "ecid")),
        "serial": text(first(hardware, "serialNumber")),
        "name": text(first(software, "name")),
        "model": text(first(hardware, "marketingName", "productType")),
        "platform": text(first(hardware, "platform")),
        "reality": text(first(hardware, "reality")),
        "os": text(first(software, "osVersionNumber")),
        "pairing": text(first(connection, "pairingState")),
        "connection": text(first(connection, "state", "tunnelState")),
        "transport": text(first(connection, "transportType")),
        "developer_mode": text(first(software, "developerModeStatus")),
    }


def public(device, full=False):
    hidden = {"ecid", "serial"} if full else {"ecid", "serial", "reality"}
    return {key: value for key, value in device.items() if key not in hidden and value is not None}


def matches(device, wanted):
    identifiers = (device[key] for key in ("identifier", "udid", "ecid", "serial"))
    return device["name"] == wanted or wanted.casefold() in {
        value.casefold() for value in identifiers if value}


def bundle_path(value):
    if not isinstance(value, str):
        return None
    path = unquote(urlsplit(value).path) if value.startswith("file:") else value
    path = path.rstrip("/")
    return path.removeprefix("/private") if path.startswith("/private/var/") else path


def app_processes(processes, app_url):
    root = bundle_path(app_url)
    if not root:
        raise QueryError("unexpected_json", "processes", {"message": "Installed app has no bundle URL"})
    found = []
    for process in processes:
        path, pid = bundle_path(process.get("executable")), process.get("processIdentifier")
        if path and path.startswith(root + "/") and type(pid) is int:
            found.append({"pid": pid, "kind": "app" if path.rpartition("/")[0] == root else "embedded"})
    return sorted(found, key=lambda item: (item["kind"], item["pid"]))


def collect(options):
    deadline = time.monotonic() + options.timeout
    report = {"status": "action_needed", "issues": []}

    def issue(code, error=None):
        item = {"code": code, "action": ACTIONS[code]}
        if error:
            item["step"] = error.step
            if error.detail:
                item["error"] = error.detail
        report["issues"].append(item)

    def failed(error, code=None):
        report["status"] = "failed"
        issue(code or error.code, error)

    try:
        mismatch = coredevice_mismatch(deadline)
    except QueryError as error:
        failed(error)
        return report
    if mismatch:
        report["coredevice"] = mismatch
        issue("coredevice_setup")
        return report
    try:
        devices = [describe(raw) for raw in rows(query(LIST, (), deadline), "devices", "devices")]
    except QueryError as error:
        failed(error)
        return report
    if options.device:
        devices = [d for d in devices if matches(d, options.device)]
    # Missing metadata never proves a device is physical or absent.
    definite = [d for d in devices if d["reality"] == "physical" and d["platform"] in PLATFORMS]
    unknown = [d for d in devices if d not in definite and d["reality"] in (None, "physical")
               and d["platform"] in (None, *PLATFORMS)]
    if len(definite) != 1 or unknown:
        shown = definite + unknown
        if shown:
            report["candidates"] = [public(d, full=d in unknown) for d in shown[:MAX_ITEMS]]
            report["candidate_count"] = len(shown)
        if len(definite) > 1:
            issue("device_ambiguous")
        elif unknown:
            issue("metadata_incomplete")
        else:
            issue("device_not_found")
        return report

    device = definite[0]
    report["device"] = public(device)
    if device["pairing"] not in (None, "paired"):
        issue("device_unpaired")
        return report
    if device["connection"] == "unavailable":
        issue("device_unavailable")
        return report
    if device["developer_mode"] == "disabled":
        issue("developer_mode_off")
    missing = [field for field, known in (
        ("pairing", device["pairing"] == "paired"),
        ("connection", device["connection"] is not None),
        ("developer_mode", device["developer_mode"] in ("enabled", "disabled"))) if not known]
    if missing:
        issue("state_unknown")
        report["issues"][-1]["fields"] = missing
    target = device["identifier"] or device["udid"]
    if not target or target.startswith("-"):
        failed(QueryError("unexpected_json", "devices", {"message": "Device has no identifier"}))
        return report
    selected = ("--device", target)

    try:
        lock = query(LOCK, selected, deadline)
        required, unlocked = lock.get("passcodeRequired"), lock.get("unlockedSinceBoot")
        report["lock"] = {"passcode_required": required if isinstance(required, bool) else None,
                          "unlocked_since_boot": unlocked if isinstance(unlocked, bool) else None}
        if required is True or unlocked is False:
            issue("locked")
        elif required is not False:
            issue("lock_unknown")
    except QueryError as error:
        failed(error, "lock_unknown" if error.code == "query_failed" else None)
        if error.code == "timeout":
            return report

    if options.bundle_id:
        try:
            # Include TestFlight and App Store installs, then repeat the exact match locally.
            result = query(APPS, (*selected, "--include-default-apps", "--include-app-clips",
                                  "--bundle-id", options.bundle_id), deadline)
            apps = [app for app in rows(result, "apps", "apps")
                    if app.get("bundleIdentifier") == options.bundle_id]
        except QueryError as error:
            failed(error, "app_unknown" if error.code == "query_failed" else None)
            return report
        if not apps:
            report["app"] = {"bundle_id": options.bundle_id, "installed": False}
            issue("app_missing")
            return report
        app = apps[0]
        version, build = text(app.get("version")), text(app.get("bundleVersion"))
        report["app"] = {"bundle_id": options.bundle_id, "installed": True,
                         "version": version, "build": build}
        if options.version and version != options.version:
            issue("version_mismatch")
        if options.build and build != options.build:
            issue("build_mismatch")
        try:
            running = app_processes(
                rows(query(PROCESSES, selected, deadline), "runningProcesses", "processes"), app.get("url"))
            report["app"]["processes"] = running[:MAX_ITEMS]
            report["app"]["running"] = any(item["kind"] == "app" for item in running)
            if options.running and not report["app"]["running"]:
                issue("not_running")
        except QueryError as error:
            failed(error, "process_unknown" if error.code == "query_failed" else None)
    return report


def inspect(options):
    report = collect(options)
    if report["status"] != "failed":
        codes = {item["code"] for item in report["issues"]}
        report["status"] = "ready" if not codes else "inconclusive" if codes <= UNKNOWN else "action_needed"
    return report


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--device", help="identifier, UDID, ECID, serial number or exact name")
    parser.add_argument("--bundle-id", help="installed app to inspect")
    parser.add_argument("--version", help="expected CFBundleShortVersionString")
    parser.add_argument("--build", help="expected CFBundleVersion")
    parser.add_argument("--running", action="store_true", help="require the main app process")
    parser.add_argument("--timeout", type=int, default=30, help="total seconds for all queries, 5 to 120 (default: 30)")
    options = parser.parse_args(argv)
    if not 5 <= options.timeout <= 120:
        parser.error("--timeout must be from 5 to 120")
    if not options.bundle_id and (options.version or options.build or options.running):
        parser.error("--version, --build and --running require --bundle-id")
    for name in ("device", "bundle_id"):
        value = getattr(options, name)
        if value is not None and (not value.strip() or value.startswith("-")):
            parser.error(f"--{name.replace('_', '-')} needs a nonempty value")
    return options


def main(argv=None):
    report = inspect(parse(argv))
    print(json.dumps(report, indent=2))
    return {"ready": 0, "action_needed": 1, "inconclusive": 1, "failed": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
