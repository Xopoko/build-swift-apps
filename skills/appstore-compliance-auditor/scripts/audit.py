"""Offline App Review evidence from one product, optionally compared with its IPA and sources."""
from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import stat
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from xml.parsers.expat import ExpatError

LIMIT = 8 * 1024 * 1024
APPLE = "https://developer.apple.com/"
RULES = {
    "manifest": "documentation/technotes/tn3181-debugging-invalid-privacy-manifest",
    "tracking": "documentation/technotes/tn3182-adding-privacy-tracking-keys-to-your-privacy-manifest",
    "reasons": "documentation/technotes/tn3183-adding-required-reason-api-entries-to-your-privacy-manifest",
    "sdk": "support/third-party-SDK-requirements/",
    "review": "app-store/review/guidelines/",
}
SIGNALS = {
    "UserDefaults": r"\b(?:NS)?UserDefaults\b|@AppStorage\b",
    "DiskSpace": r"\b(?:volumeAvailableCapacity\w*|systemFreeSize|statfs)\b",
    "FileTimestamp": r"\b(?:contentModificationDateKey|fileModificationDate|creationDateKey)\b",
    "ActiveKeyboards": r"\bactiveInputModes\b",
    "SystemBootTime": r"\b(?:systemUptime|mach_absolute_time)\b",
    "NSCameraUsageDescription": r"AVCaptureDevice.*\.video|sourceType\s*=\s*\.camera",
    "NSMicrophoneUsageDescription": r"\b(?:AVAudioRecorder|requestRecordPermission)\b",
    "NSLocationWhenInUseUsageDescription": r"\brequestWhenInUseAuthorization\b",
    "NSPhotoLibraryUsageDescription": r"\bPHPhotoLibrary\.requestAuthorization\b",
    "NSUserTrackingUsageDescription": r"\brequestTrackingAuthorization\b",
    "unfinished": r"\b(?:FIXME|TODO|fatalError|localhost)\b|lorem ipsum",
}


def files(root, skip=()):
    def fail(error):
        raise error

    for folder, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if d not in skip and not (Path(folder) / d).is_symlink())
        for name in sorted(names):
            p = Path(folder) / name
            if not p.is_symlink() and p.is_file():
                yield p


def relevant(p):
    return p.suffix == ".xcprivacy" or (
        p.name == "Info.plist" and
        (p.parent.parent if p.parent.name == "Contents" else p.parent).suffix in {".app", ".appex", ".xpc"}
    )


def executable_location(path):
    return len(path.parts) == 1 or path.parent.as_posix() == "Contents/MacOS"


def product(path, binaries):
    if path.suffix == ".ipa":
        with zipfile.ZipFile(path) as ipa:
            roots = set()
            for item in ipa.infolist():
                p = PurePosixPath(item.filename)
                if len(p.parts) < 3 or p.parts[0] != "Payload" or not p.parts[1].endswith(".app"):
                    continue
                roots.add(p.parts[1])
                relative = PurePosixPath(*p.parts[2:])
                if (executable_location(relative) and not item.is_dir() and item.file_size
                        and not stat.S_ISLNK(item.external_attr >> 16)):
                    binaries.add(str(relative))
                if not relevant(p):
                    continue
                if ".." in p.parts or stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError
                with ipa.open(item) as f:
                    yield str(relative), f.read(LIMIT + 1)
            if len(roots) != 1:
                raise ValueError
        return
    if path.suffix == ".xcarchive":
        path, = (path / "Products/Applications").glob("*.app")
    if path.suffix != ".app" or not path.is_dir() or path.is_symlink():
        raise ValueError
    for p in files(path):
        relative = p.relative_to(path)
        if executable_location(relative) and p.stat().st_size:
            binaries.add(relative.as_posix())
        if relevant(p):
            with p.open("rb") as f:
                yield relative.as_posix(), f.read(LIMIT + 1)


def strings(values):
    return isinstance(values, list) and all(isinstance(s, str) and s.strip() for s in values)


def manifest(data, issue):
    tracking = data.get("NSPrivacyTracking", False)
    domains = data.get("NSPrivacyTrackingDomains", [])
    if type(tracking) is not bool or not strings(domains) or bool(domains) != tracking:
        issue("blocker", "tracking", "Check tracking flag, string array and declared domains together")
    elif any("/" in domain or "?" in domain for domain in domains):
        issue("blocker", "manifest", "NSPrivacyTrackingDomains must contain bare domains without paths or queries")
    categories = set()
    for key in ("NSPrivacyAccessedAPITypes", "NSPrivacyCollectedDataTypes"):
        entries = data.get(key, [])
        if not isinstance(entries, list):
            issue("blocker", "manifest", key + " must be an array")
            continue
        if key == "NSPrivacyAccessedAPITypes" and key in data and not entries:
            issue("blocker", "manifest", "Declare the required reason APIs used or omit NSPrivacyAccessedAPITypes")
        field = key[:-1]
        for i, entry in enumerate(entries):
            label = f"{key}[{i}]"
            value = entry.get(field) if isinstance(entry, dict) else None
            if not isinstance(value, str) or not value.strip():
                issue("blocker", "manifest", label + " needs a nonempty " + field)
                continue
            if key == "NSPrivacyAccessedAPITypes":
                reasons = entry.get(field + "Reasons")
                if not strings(reasons) or not reasons:
                    issue("blocker", "reasons", label + " needs approved reasons")
                else:
                    categories.add(value)
            else:
                purposes = entry.get(field + "Purposes")
                if not strings(purposes) or not purposes or any(
                    type(entry.get(field + suffix)) is not bool for suffix in ("Linked", "Tracking")
                ):
                    issue("blocker", "manifest", label + " needs purposes and linked/tracking booleans")
    return categories


def inspect(path, tag, add):
    plists = {}
    seen = set()
    app_categories = set()
    binaries = set()
    for name, raw in product(path, binaries):
        def issue(level, rule, detail):
            add(level, rule, tag + "/" + name, detail)

        if name in seen or len(raw) > LIMIT:
            raise ValueError
        seen.add(name)
        try:
            data = plistlib.loads(raw)
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, ExpatError, plistlib.InvalidFileException, TypeError, OverflowError):
            issue("blocker", "manifest" if name.endswith(".xcprivacy") else "review",
                  "Expected a readable property list dictionary")
            continue
        plists[name] = data
        if name.endswith(".xcprivacy"):
            if PurePosixPath(name).name != "PrivacyInfo.xcprivacy":
                issue("warning", "sdk", "Check manifest filename and bundle placement")
            categories = manifest(data, issue)
            if name in ("PrivacyInfo.xcprivacy", "Contents/Resources/PrivacyInfo.xcprivacy"):
                app_categories.update(categories)
        else:
            for k, v in data.items():
                if k.endswith("UsageDescription") and (
                    not isinstance(v, str) or not v.strip() or re.search(r"\$\(|\$\{|TODO|FIXME", v)
                ):
                    issue("warning", "review", "Verify purpose and localized value of " + k)
    main = next((plists[p] for p in ("Info.plist", "Contents/Info.plist") if p in plists), None)
    if main is None:
        add("blocker", "review", tag, "Missing or unreadable main Info.plist")
    else:
        executable = main.get("CFBundleExecutable")
        prefix = "" if "Info.plist" in plists else "Contents/MacOS/"
        if (not isinstance(executable, str) or not executable.strip() or "/" in executable
                or prefix + executable not in binaries):
            add("blocker", "review", tag, "CFBundleExecutable must name a nonempty main executable")
        for key in ("CFBundleIdentifier", "CFBundleShortVersionString", "CFBundleVersion"):
            if not isinstance(main.get(key), str) or not main[key].strip():
                add("blocker", "review", tag, "Check missing or invalid " + key)
    if not any(n.endswith(".xcprivacy") for n in seen):
        add("unverified", "sdk", tag, "Check applicability of SDK and required reason declarations")
    return plists, main or {}, app_categories


def compare(first, second, add):
    for name in sorted(first.keys() | second.keys()):
        if name not in first or name not in second:
            add("warning", "review", name, "File present only in " + ("product" if name in first else "export"))
        elif name.endswith(".xcprivacy"):
            if first[name] != second[name]:
                add("warning", "manifest", name, "Manifest differs between product and export")
        else:
            keys = first[name].keys() | second[name].keys()
            for key in sorted(keys):
                identity = key in ("CFBundleIdentifier", "CFBundleShortVersionString", "CFBundleVersion")
                if (identity or key.endswith("UsageDescription") or key in ("UIDeviceFamily", "CFBundleExecutable")) and (
                    first[name].get(key) != second[name].get(key)
                ):
                    add("blocker" if identity else "warning", "review", name, "Export differs for " + key)


def sources(root, main, categories, add):
    if not root.is_dir():
        raise ValueError
    seen = set()
    for p in files(root, {".git", ".build", "DerivedData", "Pods", "node_modules", ".swiftpm"}):
        if p.suffix not in {".swift", ".m", ".mm", ".c"}:
            continue
        with p.open(encoding="utf-8", errors="replace") as f:
            for number, line in enumerate(f, 1):
                for label, pattern in SIGNALS.items():
                    if label in seen or not re.search(pattern, line):
                        continue
                    seen.add(label)
                    where = f"source/{p.relative_to(root).as_posix()}:{number}"
                    if label == "unfinished":
                        add("warning", "review", where, "Check reachability of potential placeholder or debug path")
                    elif label.endswith("UsageDescription"):
                        if label not in main:
                            add("unverified", "review", where, "Check target and need for " + label)
                    elif "NSPrivacyAccessedAPICategory" + label not in categories:
                        add("unverified", "reasons", where, "Check owning target and reason for " + label)
    return sorted(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path, help=".app, .xcarchive or .ipa")
    parser.add_argument("--export", type=Path, help="matching export for comparison")
    parser.add_argument("--source", type=Path, help="one target's production source directory")
    args = parser.parse_args()
    findings = []
    report = {"scope": "local structural checks only", "findings": findings,
              "unverified": ["SDK coverage and purpose", "signed entitlements", "runtime", "ASC declarations"]}

    def add(level, rule, file, detail):
        findings.append(dict(level=level, file=file, detail=detail, reference=APPLE + RULES[rule]))

    try:
        first, info, categories = inspect(args.product, "product", add)
        report["product"] = sorted(first)
        if args.export:
            second, info, categories = inspect(args.export, "export", add)
            compare(first, second, add)
            report["export"] = sorted(second)
        if args.source:
            report["signals"] = sources(args.source, info, categories, add)
        code = int(any(row["level"] == "blocker" for row in findings))
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError):
        report["error"] = "Incomplete scan. Check input type, bundle layout, duplicates and 8 MiB plist limit."
        code = 2
    report["result"] = ["no-local-blockers", "blocked", "incomplete"][code]
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
