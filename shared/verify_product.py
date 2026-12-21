#!/usr/bin/env python3
"""Compare an expected .app with an installed copy. Read-only and offline."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import struct
import sys
import uuid


KEYS = (
    "CFBundleIdentifier", "CFBundleShortVersionString", "CFBundleVersion",
    "CFBundleExecutable", "CFBundleSupportedPlatforms",
)
EXITS = {"match": 0, "uuid-match": 0, "shown": 0, "mismatch": 1, "inconclusive": 3}
ARCHS = {
    (0x01000007, 3): "x86_64", (0x01000007, 8): "x86_64h",
    (0x0100000C, 0): "arm64", (0x0100000C, 2): "arm64e",
}
LC_UUID = 0x1B


class Unproven(Exception):
    """The inputs cannot establish a match or a mismatch."""


def slice_uuid(stream, offset, size):
    """Return the architecture and LC_UUID of one little-endian Mach-O slice."""
    stream.seek(offset)
    head = stream.read(28)
    if len(head) < 28 or head[:4] not in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
        raise Unproven("unsupported or truncated Mach-O")
    cpu, subtype, _, count, length = struct.unpack_from("<5I", head, 4)
    header = 32 if head[0] == 0xCF else 28
    if header + length > size:
        raise Unproven("truncated Mach-O load commands")
    stream.seek(offset + header)
    commands = stream.read(length)
    subtype &= 0xFFFFFF
    arch = ARCHS.get((cpu, subtype), f"{cpu}:{subtype}")
    position = 0
    for _ in range(count):
        if position + 8 > len(commands):
            raise Unproven("malformed Mach-O load commands")
        command, step = struct.unpack_from("<2I", commands, position)
        if step < 8 or position + step > len(commands):
            raise Unproven("malformed Mach-O load commands")
        if command == LC_UUID and step == 24:
            return arch, str(uuid.UUID(bytes=commands[position + 8:position + 24])).upper()
        position += step
    return arch, None


def macho_uuids(path):
    """Map each architecture to its UUID. Return None for other file types."""
    size = path.stat().st_size
    with path.open("rb") as stream:
        head = stream.read(8)
        if head[:4] in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
            slices = [(0, size)]
        elif head[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf") and len(head) == 8:
            count = struct.unpack(">I", head[4:])[0]
            # Java class files share this magic. Their version reads as a large count.
            if not 0 < count < 32:
                return None
            entry = struct.Struct(">2I2Q2I" if head[3] == 0xBF else ">5I")
            table = stream.read(entry.size * count)
            if len(table) != entry.size * count:
                raise Unproven("truncated universal binary")
            slices = [fields[2:4] for fields in entry.iter_unpack(table)]
        else:
            return None
        result = {}
        for offset, length in slices:
            if offset + length > size:
                raise Unproven("truncated universal binary")
            arch, value = slice_uuid(stream, offset, length)
            if arch in result:
                raise Unproven("duplicate Mach-O architecture")
            result[arch] = value
        return result


def file_facts(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    facts = {"sha256": digest.hexdigest()}
    uuids = macho_uuids(path)
    if uuids is not None:
        facts["uuids"] = uuids
    return facts


class Product:
    def __init__(self, path):
        self.root = Path(path).resolve()
        mac = self.root / "Contents/Info.plist"
        plist = mac if mac.is_file() else self.root / "Info.plist"
        try:
            with plist.open("rb") as stream:
                info = plistlib.load(stream)
        except OSError:
            raise Unproven("Info.plist is missing or unreadable") from None
        except Exception:
            # Damaged plists raise several unrelated parser errors.
            raise Unproven("Info.plist is malformed") from None
        if not isinstance(info, dict):
            raise Unproven("Info.plist is not a dictionary")
        self.identity = {}
        for key in KEYS:
            value = info.get(key)
            if key == "CFBundleSupportedPlatforms" and isinstance(value, list):
                value = ", ".join(sorted(map(str, value)))
            if value is not None and not isinstance(value, str):
                raise Unproven(f"{key} has an unexpected type")
            self.identity[key] = value
        name = self.identity["CFBundleExecutable"]
        if not self.identity["CFBundleIdentifier"] or not name:
            raise Unproven("CFBundleIdentifier or CFBundleExecutable is missing")
        if name in (".", "..") or "/" in name or "\\" in name:
            raise Unproven("CFBundleExecutable is not a file name")
        self.executable = ("Contents/MacOS/" if plist == mac else "") + name
        main = self.file(self.executable)
        if main is None or not main.stat().st_size:
            raise Unproven("main executable is missing or empty")

    def file(self, relative):
        path = (self.root / relative).resolve()
        if self.root not in path.parents:
            raise Unproven(f"{relative} points outside the bundle")
        return path if path.is_file() else None

    def facts(self, relative):
        path = self.file(relative)
        return file_facts(path) if path else None

    def code(self):
        """Debug builds can keep app code beside a small, stable launcher."""
        debug = self.executable + ".debug.dylib"
        return [self.executable] + ([debug] if self.file(debug) else [])


def compare_file(expected, installed):
    """Return the strongest supported result for one bundle file."""
    if expected is None or installed is None:
        sides = [n for n, v in (("expected", expected), ("installed", installed)) if v is None]
        return "missing-in-" + ("both" if len(sides) == 2 else sides[0])
    if expected["sha256"] == installed["sha256"]:
        return "sha256"
    before, after = expected.get("uuids"), installed.get("uuids")
    if before is None or after is None:
        return "different"
    # Installation can thin a universal binary. An added slice is a new product.
    if any(arch not in before for arch in after):
        return "different"
    pairs = [(before[arch], after[arch]) for arch in after]
    if any(a and b and a != b for a, b in pairs):
        return "different"
    return "uuid" if all(a and b for a, b in pairs) else "no-uuid"


def resource_name(value):
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
        raise argparse.ArgumentTypeError("use a file path relative to the .app root")
    return str(path)


def load(side, path):
    try:
        return Product(path)
    except Unproven as error:
        raise Unproven(f"{side}: {error}") from None


def show(path, resources):
    product = load("product", path)
    files = {name: product.facts(name) for name in dict.fromkeys(product.code() + resources)}
    status = "inconclusive" if None in files.values() else "shown"
    return {"status": status, "identity": product.identity, "files": files}


def compare(expected_path, installed_path, resources):
    expected, installed = load("expected", expected_path), load("installed", installed_path)
    if os.path.samefile(expected.root, installed.root):
        raise Unproven("both paths are the same bundle")
    differences = {
        key: {"expected": expected.identity[key], "installed": installed.identity[key]}
        for key in KEYS if expected.identity[key] != installed.identity[key]
    }
    names = dict.fromkeys(expected.code() + installed.code() + resources)
    files = {}
    for name in names:
        before, after = expected.facts(name), installed.facts(name)
        files[name] = {"result": compare_file(before, after), "expected": before, "installed": after}
    results = {item["result"] for item in files.values()}
    if differences or any(r == "different" or r.startswith("missing") for r in results):
        status = "mismatch"
    elif "no-uuid" in results:
        status = "inconclusive"
    else:
        status = "uuid-match" if "uuid" in results else "match"
    return {
        "status": status, "identity": expected.identity,
        "identity_differences": differences, "files": files,
    }


LIMITS = {
    "uuid": "uuid proves linker identity, not identical bytes",
    "no-uuid": "changed code has no UUID to compare",
}


def brief(report):
    """Drop hashes. Keep each file's result, installed UUIDs and the proof limits."""
    if "files" not in report:
        return report
    identity = report["identity"]
    short = {
        "status": report["status"],
        "id": identity["CFBundleIdentifier"],
        "version": identity["CFBundleShortVersionString"],
        "build": identity["CFBundleVersion"],
    }
    if "identity_differences" not in report:
        # One bundle: report presence and UUIDs only. There is nothing to match.
        files = report["files"]
        short["files"] = {name: "missing" if item is None else "present" for name, item in files.items()}
        uuids = {name: item["uuids"] for name, item in files.items() if item and "uuids" in item}
        if uuids:
            short["uuids"] = uuids
        short["limits"] = ["single bundle, no comparison made"]
        return short
    short["files"] = {name: item["result"] for name, item in report["files"].items()}
    if report["identity_differences"]:
        short["differences"] = report["identity_differences"]
    uuids = {
        name: item["installed"]["uuids"] for name, item in report["files"].items()
        if item["installed"] and "uuids" in item["installed"]
    }
    if uuids:
        short["installed_uuids"] = uuids
    results = set(short["files"].values())
    short["limits"] = [LIMITS[r] for r in LIMITS if r in results] + [
        "bundles only, not the running process or source"]
    return short


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, paths in (("show", ["app"]), ("compare", ["expected", "installed"])):
        command = commands.add_parser(name)
        for path in paths:
            command.add_argument(path)
        command.add_argument(
            "--resource", action="append", default=[], type=resource_name, metavar="PATH",
            help="also check this file, relative to the .app root (repeatable)",
        )
        command.add_argument("--brief", action="store_true", help="print one line without hashes")
    options = parser.parse_args(args)
    try:
        if options.command == "show":
            report = show(options.app, options.resource)
        else:
            report = compare(options.expected, options.installed, options.resource)
    except Unproven as error:
        report = {"status": "inconclusive", "reason": str(error)}
    except (OSError, RuntimeError) as error:
        # Keep local paths out of the report. Symlink loops can raise RuntimeError.
        detail = getattr(error, "strerror", None) or type(error).__name__
        report = {"status": "inconclusive", "reason": f"cannot read a bundle file: {detail}"}
    if options.brief:
        print(json.dumps(brief(report), separators=(",", ":")))
    else:
        print(json.dumps(report, indent=2))
    return EXITS[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
