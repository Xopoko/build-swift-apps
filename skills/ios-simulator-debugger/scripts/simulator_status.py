"""Print read-only JSON status for one Simulator UDID. Never boot, install or repair."""
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import uuid


CORE = Path("/Library/Developer/PrivateFrameworks/CoreSimulator.framework/Versions/A/Resources/Info.plist")
SERVICE = re.compile(r"CoreSimulatorService|simdiskimaged|Connection (?:refused|invalid|interrupted)", re.I)
DENIED = re.compile(r"Operation not permitted|Permission denied", re.I)
NOT_READY = {"shutdown", "transition", "booting", "migrating", "boot-failed", "app-missing",
             "device-missing", "runtime-unavailable"}


class Unknown(Exception):
    """The probe could not establish device state."""

    def __init__(self, status, detail=""):
        super().__init__(detail)
        self.status = status


def clip(text):
    text = text.replace(str(Path.home()), "~")
    return "".join(c if c.isprintable() else " " for c in text)[:240].strip()


def last_line(text):
    return clip(next((line for line in reversed(text.splitlines()) if line.strip()), ""))


def run(args, timeout):
    """Return exit code, stdout and stderr. The code is None after a timeout."""
    env = dict(os.environ, NSUnbufferedIO="YES")
    try:
        done = subprocess.run(["xcrun", *args], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=timeout, env=env)
        code, out, err = done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired as error:
        code, out, err = None, error.stdout, error.stderr
    except OSError as error:
        raise Unknown("tool-unavailable", clip(str(error))) from error
    return code, (out or b"").decode("utf-8", "replace"), (err or b"").decode("utf-8", "replace")


def require(result, action):
    code, out, err = result
    if code == 0:
        return out
    if SERVICE.search(err):
        raise Unknown("service-unavailable", "CoreSimulatorService connection failed")
    if DENIED.search(err):
        raise Unknown("access-denied", last_line(err))
    if code is None:
        raise Unknown("timeout", f"{action} did not finish")
    raise Unknown("probe-failed", f"{action}: exit {code}: {last_line(err)}")


def version(text):
    parts = [int(part) for part in text.split(".")]
    while parts and not parts[-1]:
        parts.pop()
    return parts


def preflight(timeout, core=CORE):
    """Xcode's simctl wrapper runs first launch setup if CoreSimulator is outdated."""
    code, out, err = run(["--find", "simctl"], timeout)
    if code != 0:
        raise Unknown("timeout" if code is None else "tool-unavailable", last_line(err))
    try:
        wrapper = Path(out.strip()).read_bytes()
        expected = re.search(rb'^EXPECTED_VERSION="([\d.]+)"', wrapper, re.M)
        if not expected:
            return
        installed = plistlib.loads(core.read_bytes())["CFBundleVersion"]
        outdated = version(installed) < version(expected[1].decode())
    except FileNotFoundError:
        outdated = True
    except (OSError, ValueError, KeyError, plistlib.InvalidFileException) as error:
        raise Unknown("probe-failed", "Cannot compare CoreSimulator versions") from error
    if outdated:
        raise Unknown("setup-required", "Selected Xcode needs first launch setup")


def find(inventory, udid):
    matches = [(runtime, device) for runtime, devices in inventory["devices"].items()
               for device in devices if device["udid"].upper() == udid]
    if len(matches) > 1:
        raise Unknown("ambiguous", f"{len(matches)} devices match this UDID")
    if not matches:
        return None, None, None
    identifier, device = matches[0]
    runtimes = [item for item in inventory["runtimes"] if item["identifier"] == identifier]
    if len(runtimes) > 1:
        raise Unknown("ambiguous", f"{len(runtimes)} runtimes match {identifier}")
    return device, identifier, runtimes[0] if runtimes else None


def boot(udid, timeout):
    # Without -b this only monitors. A shut down device would wait until the timeout.
    code, out, err = run(["simctl", "bootstatus", udid], timeout)
    lines = [line for line in out.splitlines() if not line.startswith("Monitoring boot status")]
    message = last_line("\n".join(lines))
    text = "\n".join(lines)
    if re.search(r"Data Migration Failed|Device boot failed", text):
        failure = next(line for line in lines if "ailed" in line)
        return "boot-failed", clip(failure)
    if code is None and not SERVICE.search(err):
        if "Device is shutdown or shutting down" in message or "Waiting for next boot" in message:
            return "shutdown", message
        if "Migration" in message:
            return "migrating", message
        if message:
            return "booting", message
        raise Unknown("timeout", "bootstatus reported no progress")
    require((code, out, err), "bootstatus")
    if re.search(r"\bFinished\b|Device already booted", text):
        return "ready", message
    raise Unknown("probe-failed", f"Unrecognized boot result: {message}")


def app(udid, bundle, timeout):
    code, out, err = run(["simctl", "get_app_container", udid, bundle, "app"], timeout)
    if code and re.search(r"domain=NSPOSIXErrorDomain, code=2\)", err):
        return None
    path = Path(require((code, out, err), "get_app_container").strip())
    try:
        info = plistlib.loads((path / "Info.plist").read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException) as error:
        raise Unknown("probe-failed", "Cannot read the installed Info.plist") from error
    if info.get("CFBundleIdentifier") != bundle:
        raise Unknown("probe-failed", "Installed bundle identifier does not match")
    return {"version": info.get("CFBundleShortVersionString"), "build": info.get("CFBundleVersion"),
            "executable": info.get("CFBundleExecutable")}


def inspect(udid, bundle, timeout, report):
    preflight(timeout)
    output = require(run(["simctl", "list", "--json"], timeout), "list")
    try:
        inventory = json.loads(output)
        device, identifier, runtime = find(inventory, udid)
        report["otherBooted"] = sum(item["state"] == "Booted" and item["udid"].upper() != udid
                                    for devices in inventory["devices"].values() for item in devices)
        if device is None:
            return "device-missing", "Not in the default device set"
        state = device["state"]
        report["device"] = {"state": state, "type": device.get("deviceTypeIdentifier")}
        report["runtime"] = {"id": identifier, "build": (runtime or {}).get("buildversion"),
                             "available": bool(runtime and runtime.get("isAvailable"))}
        available = report["runtime"]["available"] and device.get("isAvailable") is not False
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise Unknown("probe-failed", "Unexpected simctl JSON") from error
    if not available:
        reason = device.get("availabilityError") or (runtime or {}).get("availabilityError")
        return "runtime-unavailable", clip(str(reason or "Runtime missing or unavailable"))
    if state == "Shutdown":
        return "shutdown", "Boot and app state were not probed"
    if state in ("Creating", "Shutting Down"):
        return "transition", state
    if state not in ("Booted", "Booting"):
        raise Unknown("probe-failed", f"Unrecognized device state: {clip(state)}")
    status, detail = boot(udid, timeout)
    if status == "ready" and bundle:
        report["app"] = dict(app(udid, bundle, timeout) or {}, bundle=bundle)
        report["app"]["installed"] = len(report["app"]) > 1
        if not report["app"]["installed"]:
            return "app-missing", "Bundle is not installed on this device"
    return status, detail


def seconds(value):
    number = float(value)
    if not 1 <= number <= 60:
        raise argparse.ArgumentTypeError("choose 1 to 60 seconds")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Exit 0: ready. 1: not ready. 2: unknown.")
    parser.add_argument("--udid", required=True, type=uuid.UUID)
    parser.add_argument("--bundle-id")
    parser.add_argument("--timeout", type=seconds, default=10, help="seconds per probe, 1 to 60")
    args = parser.parse_args(argv)
    if args.bundle_id is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", args.bundle_id):
        parser.error("Pass one exact bundle identifier")
    udid = str(args.udid).upper()
    report = {"udid": udid}
    try:
        status, detail = inspect(udid, args.bundle_id, args.timeout, report)
    except Unknown as error:
        status, detail = error.status, str(error)
    print(json.dumps(dict(report, status=status, detail=detail), sort_keys=True))
    return 0 if status == "ready" else 1 if status in NOT_READY else 2


if __name__ == "__main__":
    sys.exit(main())
