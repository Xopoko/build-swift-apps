#!/usr/bin/env python3
"""Read the Developer pane over Wi-Fi using an isolated, temporary XCUITest."""
import argparse
import datetime
import json
import os
from pathlib import Path
import plistlib
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

HERE = Path(__file__).resolve().parent
PAGES = ("HANGTRACER_EXTERNAL_CONFIGURE", "PERFORMANCE_TRACE", "NLC", "NCO",
         "QUICK_SWITCH", "L4S_SETTINGS", "HOME_EXTENSIONS", "VideoSubscriberAccountSettings",
         "DEVICE_MANAGEMENT_ESSO", "APP_MANAGED_FEATURES_DEVELOPER_SETTINGS",
         "METAL_HUD_CONFIG", "WIRELESS_INSIGHTS_TESTING.0")


def device_query(folder, *args):
    output = folder / "result.json"
    output.unlink(missing_ok=True)
    rc = subprocess.run(["xcrun", "devicectl", *args, "-q", "--timeout", "20",
                         "--json-output", str(output)], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, timeout=35)
    if rc.returncode or not output.exists():
        raise RuntimeError("devicectl: " + " ".join(args[:3] if args[0] == "device" else args[:2]) + " failed")
    return json.loads(output.read_text())["result"]


def select_phone(folder, selector, describe):
    devices = device_query(folder, "list", "devices")["devices"]
    phones = []
    for raw in devices:
        device = describe(raw)
        if device["reality"] != "physical" or not (device["model"] or "").startswith("iPhone"):
            continue
        if selector in (device["udid"], device["identifier"], device["model"]):
            phones.append(device)
    if len(phones) != 1 or not phones[0]["udid"]:
        raise RuntimeError("Expected one physical iPhone. Use an exact model or a unique local device ID.")
    device = phones[0]
    if device["pairing"] != "paired" or device["transport"] != "localNetwork":
        raise RuntimeError("Expected paired iPhone over localNetwork.")
    if device["developer_mode"] != "enabled":
        raise RuntimeError("Developer Mode is not confirmed.")
    print(device["model"], "iOS", device["os"] or "unknown", "localNetwork")
    return device["udid"]


def check_access(folder, udid):
    lock = device_query(folder, "device", "info", "lockState", "--device", udid)
    if lock.get("passcodeRequired") is not False or lock.get("unlockedSinceBoot") is not True:
        raise RuntimeError("Unlock the selected iPhone before UI Automation.")
    processes = device_query(folder, "device", "info", "processes", "--device", udid)
    if any(p.get("executable", "").endswith("-Runner") for p in processes["runningProcesses"]):
        raise RuntimeError("Another test runner is active. Wait for its owner to finish.")


def local_team(udid):
    folder = Path.home() / "Library/Developer/Xcode/UserData/Provisioning Profiles"
    teams = set()
    for path in folder.glob("*.mobileprovision"):
        data = path.read_bytes()
        start = data.find(b"<?xml")
        if start < 0:
            continue
        try:
            profile = plistlib.loads(data[start:data.index(b"</plist>", start) + 8])
        except (ValueError, plistlib.InvalidFileException):
            continue
        ent = profile.get("Entitlements", {})
        if (udid in profile.get("ProvisionedDevices", []) and ent.get("get-task-allow")
                and re.fullmatch(r"[A-Z0-9]{10}\.\*", ent.get("application-identifier", ""))
                and profile["ExpirationDate"] > datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)):
            teams.add(profile["TeamIdentifier"][0])
    if len(teams) != 1:
        raise RuntimeError("Need one existing iOS wildcard development team covering this phone.")
    return teams.pop()


def prepare(folder, team, bundle, pages):
    source = folder / "Source"
    source.mkdir()
    shutil.copyfile(HERE / "Inspect.swift", source / "Inspect.swift")
    catalog = (HERE.parent / "references" / "catalog.md").read_text(encoding="utf-8")
    entries = re.findall(r"^\| \d+ \| ([^|]+?) \| `([A-Za-z0-9_.]+)` \|", catalog, re.M)
    switches = re.findall(r"^\| \d+ \| [^|]+? \| `([\w.]+)` \| switch \|", catalog, re.M)
    names = {code: title for title, code in entries}
    if not switches or not set(PAGES).issubset(names) or len(entries) != len(names):
        raise RuntimeError("Invalid Developer catalog.")
    (source / "Paths.swift").write_text(
        "let catalog: Set<String> = " + json.dumps(list(names)) + "\n"
        "let switchIDs: Set<String> = " + json.dumps(switches) + "\n"
        "let pages: [String] = " + json.dumps(pages) + "\n")
    (folder / "project.yml").write_text(f"""name: Inspect
targets:
  Inspect:
    type: bundle.ui-testing
    platform: iOS
    deploymentTarget: '17.0'
    sources: [Source]
    settings:
      base:
        CODE_SIGN_STYLE: Automatic
        DEVELOPMENT_TEAM: '{team}'
        PRODUCT_BUNDLE_IDENTIFIER: '{bundle}'
        GENERATE_INFOPLIST_FILE: YES
        TARGETED_DEVICE_FAMILY: '1'
        SWIFT_VERSION: '5.0'
schemes:
  Inspect:
    build:
      targets:
        Inspect: [test]
    test:
      targets: [Inspect]
""")
    return names


def run_checked(folder, command, timeout):
    with (folder / "test.log").open("w") as log:
        proc = subprocess.Popen(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                                env=dict(os.environ, TMPDIR=str(folder) + "/"), start_new_session=True)
        try:
            status = proc.wait(timeout)
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(12)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
            raise
    output = (folder / "test.log").read_text(errors="replace")
    if status:
        code = re.search(r"\bPREF_(?!ROW\b|PANEL\b|COMPLETE\b)[A-Z_]+\b", output)
        if code:
            reason = code.group()
        elif "locked" in output.lower():
            reason = "check lockState"
        elif "automation" in output.lower() and "timed out" in output.lower():
            reason = "check device connection and Enable UI Automation"
        elif "provisioning profile" in output.lower() or "signing certificate" in output.lower():
            reason = "check local signing and destination"
        else:
            reason = "check Xcode, runner and device access"
        visited = re.findall(r"^PREF_PANEL ([A-Za-z0-9_.]+)$", output, re.M)
        context = f" in {visited[-1]}" if visited and visited[-1] in PAGES else ""
        raise RuntimeError(f"{command[0]} exited {status}{context}: {reason}")
    return output


def inspect(folder, args):
    # Reuse the physical-device probe's check for first-launch side effects.
    probe = runpy.run_path(str(HERE.parents[1] / "ios-device-debugger/scripts/device_status.py"))
    try:
        if probe["coredevice_mismatch"](time.monotonic() + 10):
            raise RuntimeError("CoreDevice setup required. Check the selected Xcode before proceeding.")
    except probe["QueryError"]:
        raise RuntimeError("Cannot verify the Xcode devicectl wrapper.") from None
    phone = select_phone(folder, args.device, probe["describe"])
    check_access(folder, phone)
    if args.check:
        print("Unlocked. UI Automation has not been tested.")
        return
    team = local_team(phone)
    bundle = "local.settings.inspector.u" + uuid.uuid4().hex[:12]
    runner = bundle + ".xctrunner"
    pages = list(dict.fromkeys(args.page))
    names = prepare(folder, team, bundle, pages)
    run_checked(folder, ["xcodegen", "generate"], 45)
    cmd = ["xcodebuild", "-project", "Inspect.xcodeproj", "-scheme", "Inspect",
           "-destination", "platform=iOS,id=" + phone, "-jobs", "2", "-parallel-testing-enabled", "NO",
           "-derivedDataPath", str(folder / "dd"), "-disableAutomaticPackageResolution",
           "-skipPackageUpdates", "COMPILER_INDEX_STORE_ENABLE=NO"]
    print("Building the temporary UI test...", flush=True)
    run_checked(folder, cmd + ["build-for-testing"], 420)
    plist = folder / "dd/Build/Products/Debug-iphoneos/Inspect-Runner.app/Info.plist"
    if plistlib.loads(plist.read_bytes())["CFBundleIdentifier"] != runner:
        raise RuntimeError("Unexpected runner identifier.")

    def installed():
        result = device_query(folder, "device", "info", "apps", "--device", phone, "--bundle-id", runner)
        return any(app["bundleIdentifier"] == runner for app in result["apps"])

    if select_phone(folder, phone, probe["describe"]) != phone:
        raise RuntimeError("Destination changed during the build.")
    check_access(folder, phone)
    if installed():
        raise RuntimeError("Runner already present. No changes.")
    try:
        print("Reading Developer...", flush=True)
        log = run_checked(folder, cmd + ["test-without-building"], 240)
        # test-without-building and test print different success banners.
        # run_checked already requires exit 0. Require the UI test's own final marker.
        if "PREF_COMPLETE" not in log.splitlines():
            raise RuntimeError("No completion marker from the Settings UI test.")
        records = re.findall(r"^PREF_ROW\|([^|\n]+)\|([^|\n]+)\|([^|\n]+)\|END", log, re.M)
        root = [key for path, key, _ in records if path == "root"]
        if not root or [path for path, key, _ in records if key == "page"] != pages:
            raise RuntimeError("Incomplete UI report.")
        print(f"Developer: {len(root)} rows, {root.count('unmapped')} unmapped.")
        for path, key, value in records:
            name = names.get(key, key) if path == "root" else key
            print(f"{key}  {name}: {value}" if path == "root" else f"  {path} / {name}: {value}")
        for missing in sorted(names.keys() - set(root)):
            print("Not found on this device:", missing)
    finally:
        try:
            if installed():
                device_query(folder, "device", "uninstall", "app", "--device", phone, runner)
            if installed():
                raise RuntimeError("Runner still present.")
            print("Temporary runner absent.")
        except Exception as error:
            raise RuntimeError(f"Verify cleanup of {runner} on the selected iPhone: {error}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", required=True, help="exact model name, e.g. 'iPhone Air', or local ID")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="connection only, no build or UI interaction")
    group.add_argument("--page", action="append", choices=PAGES, default=[], help="additional submenu (repeatable)")
    args = parser.parse_args()
    for executable in (["xcrun"] if args.check else ["xcrun", "xcodegen", "xcodebuild"]):
        if not shutil.which(executable):
            parser.error("Missing " + executable)

    def cancel(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, cancel)
    with tempfile.TemporaryDirectory(prefix="developer-settings-") as directory:
        inspect(Path(directory), args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Inspection cancelled.")
    except subprocess.TimeoutExpired:
        sys.exit("Command timed out. Check the phone connection.")
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
