#!/usr/bin/env python3
"""Compare host Swift compilers and summarize selected project settings as JSON."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


XCODE_FIELDS = {
    "CONFIGURATION", "PROJECT_NAME", "PRODUCT_MODULE_NAME", "SDK_NAME", "PLATFORM_NAME",
    "DEPLOYMENT_TARGET_SETTING_NAME",
    "SWIFT_VERSION", "SWIFT_DEFAULT_ACTOR_ISOLATION", "SWIFT_STRICT_CONCURRENCY",
    "SWIFT_APPROACHABLE_CONCURRENCY", "SWIFT_TREAT_WARNINGS_AS_ERRORS",
    "MACOSX_DEPLOYMENT_TARGET", "IPHONEOS_DEPLOYMENT_TARGET", "TVOS_DEPLOYMENT_TARGET",
    "WATCHOS_DEPLOYMENT_TARGET", "XROS_DEPLOYMENT_TARGET",
}
PACKAGE_FIELDS = {
    "swiftLanguageMode", "swiftLanguageVersion", "defaultIsolation",
    "enableUpcomingFeature", "enableExperimentalFeature",
}


def compiler(command):
    try:
        proc = subprocess.run([*command, "-print-target-info"], capture_output=True,
                              check=True, timeout=30)
        info = json.loads(proc.stdout)
        version, triple = info["compilerVersion"], info["target"]["triple"]
        if isinstance(version, str) and version and isinstance(triple, str) and triple:
            return {"compiler": version, "host_target": triple}
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        pass
    return {"error": "Could not read " + " ".join(command) + " -print-target-info"}


def host():
    result = {"path_swiftc": compiler(["swiftc"])}
    if sys.platform == "darwin":
        result["xcrun_swiftc"] = compiler(["xcrun", "swiftc"])
        if all("compiler" in data for data in result.values()):
            result["different_compilers"] = (
                result["path_swiftc"]["compiler"] != result["xcrun_swiftc"]["compiler"]
            )
    return result


def probe(*command, env=None):
    try:
        proc = subprocess.run(command, env=env, capture_output=True, timeout=10,
                              text=True, errors="replace", check=True)
        if command[-1] == "-checkFirstLaunchStatus":
            return True
        return proc.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def environment():
    """Keep the system selection separate from tools resolved for this command."""
    data = {"path_swiftc": shutil.which("swiftc")}
    if sys.platform != "darwin":
        return data
    system = os.environ.copy()
    data["developer_dir_override"] = system.pop("DEVELOPER_DIR", None)
    data["system_selection"] = probe("xcode-select", "-p", env=system)
    data["xcode"] = probe("xcodebuild", "-version")
    tools = {name: probe("xcrun", "--find", name) for name in (
        "xcodebuild", "swiftc", "simctl", "devicectl", "xcresulttool", "xctrace",
        "xcstringstool", "mcpbridge"
    )}
    data["tools"] = tools
    if tools["xcodebuild"]:
        # Inspect the resolved installation. A shell override may select another Xcode.
        developer = Path(tools["xcodebuild"]).resolve().parent.parent.parent
        data["device_ui"] = [
            str(app) for root in (developer.parent, developer)
            for name in ("DeviceHub.app", "Simulator.app")
            for app in [root / "Applications" / name] if app.is_dir()
        ]
    sdks = probe("xcodebuild", "-showsdks")
    data["sdks"] = sorted(set(re.findall(r"-sdk\s+(\S+)", sdks))) if sdks else None
    data["available_runtimes"] = None
    # The simctl wrapper can trigger setup on a newly selected Xcode.
    data["setup_complete"] = probe("xcodebuild", "-checkFirstLaunchStatus") is not None
    if tools["simctl"] and data["setup_complete"]:
        raw = probe("xcrun", "simctl", "list", "runtimes", "-j")
        try:
            data["available_runtimes"] = [
                row["identifier"] for row in json.loads(raw)["runtimes"]
                if row["isAvailable"] is True
            ]
        except (KeyError, ValueError, TypeError):
            pass
    return data


def xcode_target(row):
    settings = row["buildSettings"]
    if not isinstance(settings, dict):
        raise ValueError
    selected = {k: v for k, v in settings.items()
                if k in XCODE_FIELDS or k.startswith("SWIFT_UPCOMING_FEATURE_")}
    active = settings.get("DEPLOYMENT_TARGET_SETTING_NAME")
    if active in selected and active.endswith("_DEPLOYMENT_TARGET"):
        selected = {k: v for k, v in selected.items()
                    if not k.endswith("_DEPLOYMENT_TARGET") or k == active}
    if settings.get("OTHER_SWIFT_FLAGS"):
        selected["has_other_swift_flags"] = True
    return {"target": row["target"], "settings": selected}


def package_target(row):
    selected = []
    for item in row.get("settings", []):
        if item["tool"] != "swift":
            continue
        for key, raw in item["kind"].items():
            if key == "unsafeFlags":
                setting = {"has_unsafe_flags": True}
            elif key in PACKAGE_FIELDS:
                setting = {key: raw.get("_0") if isinstance(raw, dict) else raw}
            else:
                continue
            if item.get("condition"):
                condition = item["condition"]
                setting["when"] = {k: v for k, v in condition.items()
                                   if k in ("config", "platformNames", "traits") and v}
            selected.append(setting)
    return {"target": row["name"], "type": row["type"], "settings": selected}


def project(data, target=None):
    """Keep declarations separate from resolved settings and actual compiler flags."""
    if isinstance(data, list):
        result = {"source": "xcodebuild"}
        targets = []
        seen = set()
        for row in data:
            # Some -alltargets invocations repeat the first target verbatim.
            signature = json.dumps(row, sort_keys=True)
            if signature not in seen:
                targets.append(xcode_target(row))
                seen.add(signature)
    else:
        version = data["toolsVersion"]
        result = {
            "source": "swiftpm-manifest",
            "tools_version": version["_version"] if isinstance(version, dict) else version,
            "package_modes": data.get("swiftLanguageModes", data.get("swiftLanguageVersions")),
            "platforms": {p["platformName"]: p["version"] for p in data.get("platforms", [])},
        }
        targets = [package_target(row) for row in data["targets"]]
    result["targets"] = [t for t in targets if target is None or t["target"] == target]
    if not result["targets"]:
        raise ValueError
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="JSON file from dump-package or -showBuildSettings, or - for stdin")
    parser.add_argument("--target", help="Keep only an exact target name from --input")
    parser.add_argument("--environment", action="store_true",
                        help="Also inspect selected tools, SDKs and Simulator runtimes on macOS")
    args = parser.parse_args()
    if args.target is not None and not args.input:
        parser.error("--target requires --input")
    result = {}
    if args.input:
        try:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            result["project"] = project(json.loads(raw), args.target)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            parser.error("Expected valid SwiftPM or Xcode JSON with at least one matching target")
    result["host"] = host()
    if args.environment:
        result["environment"] = environment()
    print(json.dumps(result, indent=2))
    return int(any("error" in data for data in result["host"].values() if isinstance(data, dict)))


if __name__ == "__main__":
    sys.exit(main())
