#!/usr/bin/env python3
"""Inspect Developer settings or apply reversible switches around one iPhone test."""
import argparse
import datetime
import json
import os
from pathlib import Path, PurePosixPath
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
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import settings_scope as scope
finally:
    sys.path.pop(0)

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
    scope.note(device["model"], "iOS", device["os"] or "unknown", "localNetwork")
    return device["udid"]


def check_access(folder, udid, pending=None):
    lock = device_query(folder, "device", "info", "lockState", "--device", udid)
    if lock.get("passcodeRequired") is not False or lock.get("unlockedSinceBoot") is not True:
        raise RuntimeError("Unlock the selected iPhone before UI Automation.")
    processes = device_query(folder, "device", "info", "processes", "--device", udid)
    runners = [p["executable"] for p in processes["runningProcesses"] if p.get("executable", "").endswith("-Runner")]
    if not runners:
        return
    # A worker killed inside XCTest may leave its own runner alive. Match
    # the exact installed app path as well as the journal's unique bundle.
    if pending and len(runners) == 1 and re.fullmatch(scope.RUNNER, pending):
        result = device_query(folder, "device", "info", "apps", "--device", udid, "--bundle-id", pending)
        owned = [app for app in result["apps"] if app["bundleIdentifier"] == pending
                 and app.get("builtByDeveloper") is True]
        if len(owned) == 1:
            url = urlsplit(owned[0].get("url", ""))
            bundle = PurePosixPath(unquote(url.path))
            if (url.scheme == "file" and bundle.is_absolute() and bundle.name == "Inspect-Runner.app"
                    and bundle / "Inspect-Runner" == PurePosixPath(runners[0])):
                device_query(folder, "device", "uninstall", "app", "--device", udid, pending)
                return check_access(folder, udid)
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


def prepare(folder, team, bundle, pages, keys=()):
    source = folder / "Source"
    source.mkdir()
    shutil.copyfile(HERE / "Inspect.swift", source / "Inspect.swift")
    catalog = (HERE.parent / "references" / "catalog.md").read_text(encoding="utf-8")
    entries = re.findall(r"^\| \d+ \| ([^|]+?) \| `([A-Za-z0-9_.]+)` \|", catalog, re.M)
    switches = re.findall(r"^\| \d+ \| [^|]+? \| `([\w.]+)` \| switch \|", catalog, re.M)
    names = {code: title for title, code in entries}
    if not switches or not set(PAGES).issubset(names) or len(entries) != len(names):
        raise RuntimeError("Invalid Developer catalog.")
    allowed = ", ".join(f'"{key}": {json.dumps(scope.CONTROLS[key])}' for key in keys)
    (source / "Paths.swift").write_text(
        "let permitted: [String: [String]] = [" + (allowed or ":") + "]\n"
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
        env = dict(os.environ, TMPDIR=str(folder) + "/")
        for key in ("BSA_CONTROL", "BSA_GOAL", "BSA_PHASE"):
            env.pop(key, None)
            env.pop("TEST_RUNNER_" + key, None)
        proc = subprocess.Popen(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                                env=env, start_new_session=True)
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
        failure = scope.NotApplied if reason in ("PREF_CHANGED_BEFORE_TAP", "PREF_SWITCH_OBSTRUCTED") else RuntimeError
        raise failure(f"{command[0]} exited {status}{context}: {reason}")
    return output


def verified(log):
    if "PREF_COMPLETE" not in log.splitlines():
        raise RuntimeError("No completion marker from the Settings UI test.")


def records_from(log, pages):
    verified(log)
    records = re.findall(r"^PREF_ROW\|([^|\n]+)\|([^|\n]+)\|([^|\n]+)\|END", log, re.M)
    root = [key for path, key, _ in records if path == "root"]
    if not root or [path for path, key, _ in records if key == "page"] != pages:
        raise RuntimeError("Incomplete UI report.")
    return records


def report(records, names):
    root = [key for path, key, _ in records if path == "root"]
    scope.note(f"Developer: {len(root)} rows, {root.count('unmapped')} unmapped.")
    for path, key, value in records:
        name = names.get(key, key) if path == "root" else key
        scope.note(f"{key}  {name}: {value}" if path == "root" else f"  {path} / {name}: {value}")
    for missing in sorted(names.keys() - set(root)):
        scope.note("Not found on this device:", missing)


def baseline(records, changes):
    observed = {}
    for key in changes:
        page, identifier, label = scope.CONTROLS[key]
        match = identifier if page == "root" else label
        values = [value for path, name, value in records if (path, name) == (page, match)]
        if len(values) == 1:
            observed[key] = values[0]
    return observed


def configuration(folder, key, goal, restoring):
    # Derive from the original build every time. Keep __TESTROOT__ relative
    # references valid by writing beside Xcode's unmodified run file.
    products = folder / "dd/Build/Products"
    path = products / "Switch.xctestrun"
    originals = [p for p in products.glob("*.xctestrun") if p != path]
    if len(originals) != 1:
        raise RuntimeError("Expected one Xcode test configuration.")
    plan = plistlib.loads(originals[0].read_bytes())
    if "TestConfigurations" in plan:
        targets = [target for config in plan["TestConfigurations"] for target in config["TestTargets"]]
    else:
        targets = [target for name, target in plan.items() if name != "__xctestrun_metadata__"]
    if len(targets) != 1 or targets[0]["BlueprintName"] != "Inspect":
        raise RuntimeError("Unexpected UI test target.")
    targets[0].setdefault("EnvironmentVariables", {}).update(
        BSA_CONTROL=key, BSA_GOAL=goal, BSA_PHASE="restore" if restoring else "apply")
    path.write_bytes(plistlib.dumps(plan))
    return path


def session(folder, phone, describe, args, journal, cancelled, recovering=False):
    changes = {} if recovering else getattr(args, "changes", {})
    keys = list(journal.undo if recovering else changes)
    pages = list(dict.fromkeys(scope.CONTROLS[k][0] for k in keys if scope.CONTROLS[k][0] != "root"))
    if not keys and not recovering:
        pages = list(dict.fromkeys(args.page))
    runner = journal.runner if recovering else "local.settings.inspector.u" + uuid.uuid4().hex[:12] + ".xctrunner"

    def installed():
        result = device_query(folder, "device", "info", "apps", "--device", phone, "--bundle-id", runner)
        return any(app["bundleIdentifier"] == runner for app in result["apps"])

    def remove_runner():
        if installed():
            device_query(folder, "device", "uninstall", "app", "--device", phone, runner)
        if installed():
            raise RuntimeError("Runner still present.")
        scope.note("Temporary runner absent.", flush=True)

    if recovering and not keys:
        remove_runner()
        journal.finish()
        return 0
    names = prepare(folder, local_team(phone), runner.removesuffix(".xctrunner"), pages, keys)
    run_checked(folder, ["xcodegen", "generate"], 45)
    destination = ["-destination", "platform=iOS,id=" + phone, "-parallel-testing-enabled", "NO"]
    cmd = ["xcodebuild", "-project", "Inspect.xcodeproj", "-scheme", "Inspect", *destination,
           "-jobs", "2", "-derivedDataPath", str(folder / "dd"), "-disableAutomaticPackageResolution",
           "-skipPackageUpdates", "COMPILER_INDEX_STORE_ENABLE=NO",
           "SWIFT_ENABLE_EXPLICIT_MODULES=NO", "CLANG_ENABLE_EXPLICIT_MODULES=NO"]
    scope.note("Building the temporary UI test...", flush=True)
    run_checked(folder, cmd + ["build-for-testing"], 420)
    plist = folder / "dd/Build/Products/Debug-iphoneos/Inspect-Runner.app/Info.plist"
    if plistlib.loads(plist.read_bytes())["CFBundleIdentifier"] != runner:
        raise RuntimeError("Unexpected runner identifier.")

    def ready(restoring=False):
        if select_phone(folder, phone, describe) != phone:
            raise RuntimeError("Destination changed during the build.")
        check_access(folder, phone, runner if restoring else None)

    def set_switch(key, goal, restoring):
        try:
            ready(restoring)
            path = configuration(folder, key, goal, restoring)
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
            raise scope.NotApplied(f"Cannot prepare {key}: {error}") from error
        log = run_checked(folder, ["xcodebuild", "test-without-building", "-xctestrun",
                                   str(path), *destination], 240)
        verified(log)
        if log.splitlines().count(f"PREF_VERIFIED|{key}|{goal}|END") != 1:
            raise RuntimeError(f"No verification after reopening {key}.")

    ready()
    if not recovering:
        if installed():
            raise RuntimeError("Runner already present. No changes.")
        if changes:
            journal.runner = runner
            journal.save()
    try:
        try:
            if recovering:
                return 0
            if cancelled():
                raise KeyboardInterrupt
            scope.note("Reading Developer...", flush=True)
            records = records_from(run_checked(folder, cmd + ["test-without-building"], 240), pages)
            if not changes:
                report(records, names)
                return 0
            journal.apply(changes, baseline(records, changes), set_switch, cancelled)
            scope.note("Starting test command...", flush=True)
            return scope.run_test(args.command, phone, cancelled)
        finally:
            if changes or recovering:
                journal.restore(set_switch)
    finally:
        try:
            remove_runner()
        except Exception as error:
            raise RuntimeError(f"Verify cleanup of {runner} on the selected iPhone: {error}") from error
        if (changes or recovering) and not journal.undo:
            journal.finish()


def inspect(folder, args, cancelled=lambda: False):
    probe = runpy.run_path(str(HERE.parents[1] / "ios-device-debugger/scripts/device_status.py"))
    try:
        if probe["coredevice_mismatch"](time.monotonic() + 10):
            raise RuntimeError("CoreDevice setup required. Check the selected Xcode before proceeding.")
    except probe["QueryError"]:
        raise RuntimeError("Cannot verify the Xcode devicectl wrapper.") from None
    phone = select_phone(folder, args.device, probe["describe"])
    if args.check:
        check_access(folder, phone)
        scope.note("Unlocked. UI Automation has not been tested.")
        return 0
    recover = getattr(args, "recover", False)
    with scope.locked(phone) as journal:
        try:
            if journal.runner:
                if not (recover or getattr(args, "changes", None)):
                    raise RuntimeError("A previous test needs --recover before inspection.")
                check_access(folder, phone, journal.runner)
                scope.note("Recovering interrupted settings session...", flush=True)
                recovery = folder / "recovery"
                recovery.mkdir()
                session(recovery, phone, probe["describe"], args, journal, cancelled, recovering=True)
            if recover:
                scope.note("No pending settings.")
                return 0
            check_access(folder, phone)
            return session(folder, phone, probe["describe"], args, journal, cancelled)
        finally:
            if journal.path.exists():
                scope.note("Recovery pending. Reconnect this iPhone and run --recover before testing.", file=sys.stderr)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--device", required=True, help="exact model name, e.g. 'iPhone Air', or local ID")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="connection only, no build or UI interaction")
    group.add_argument("--page", action="append", choices=PAGES, default=[], help="additional submenu (repeatable)")
    group.add_argument("--recover", action="store_true", help="finish any interrupted run for this phone")
    group.add_argument("--temporary", action="append", default=[], metavar="NAME[=on|off]",
                       help="repeat, then append -- COMMAND [ARG ...]. Choices: " + ", ".join(scope.CONTROLS))
    split = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:split])
    args.command = argv[split+1:]
    if (args.temporary and not args.command) or (not args.temporary and split < len(argv)):
        parser.error("--temporary requires -- COMMAND [ARG ...] and vice versa")
    try:
        args.changes = scope.parse_changes(args.temporary)
    except ValueError as error:
        parser.error(str(error))
    return args


def main():
    args = parse_args(sys.argv[1:])
    for executable in (["xcrun"] if args.check or args.recover else ["xcrun", "xcodegen", "xcodebuild"]):
        if not shutil.which(executable):
            sys.exit("Missing " + executable)
    parent = os.environ.pop("BSA_SETTINGS_PARENT", None)
    stopping = False

    def cancel(*_):
        nonlocal stopping
        if not parent:
            raise KeyboardInterrupt
        stopping = True

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, cancel)
    if (args.changes or args.recover) and not parent:
        script = Path(__file__).resolve()
        status = scope.supervise(script, sys.argv[1:])
        if status < 0 and args.changes:
            # The worker died by signal. The wrapper can still replay the
            # journal. Never repeat the user's command or recurse on failure.
            scope.note("Settings worker interrupted. Checking for pending changes.", flush=True)
            scope.supervise(script, ["--device", args.device, "--recover"])
        return status if status >= 0 else 128 - status

    def cancelled():
        return stopping or (parent and str(os.getppid()) != parent)

    # A worker removes its own build and logs. If it crashes, its supervisor
    # owns the enclosing temporary directory and removes everything there.
    root = os.environ.pop("BSA_SETTINGS_SCRATCH", None) if parent else None
    try:
        with tempfile.TemporaryDirectory(prefix="developer-settings-", dir=root) as directory:
            return inspect(Path(directory), args, cancelled)
    finally:
        if root and str(os.getppid()) != parent:
            Path(root).rmdir()  # The supervisor died. Only remove an empty directory.


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.TimeoutExpired:
        sys.exit("Command timed out. Check the phone connection.")
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
