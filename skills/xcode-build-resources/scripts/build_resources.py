#!/usr/bin/env python3
"""Inspect and coordinate DerivedData and SwiftPM scratch paths for local CLI builds.

Locks are advisory. They serialize only runs started through this helper.
Other users are reported from a process snapshot. Nothing existing is deleted.
"""

import argparse
import ctypes
import getpass
import glob
import hashlib
import json
import math
import os
import plistlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

BUSY = 75
BUILD_TOOLS = {"xcodebuild", "swift-build", "swift-test", "swift-run", "swift-package"}
SERVICES = {"SWBBuildService", "XCBBuildService"}
IDE = {"Xcode", "sourcekit-lsp"}
SETTING = re.compile(r"(SYMROOT|OBJROOT|BUILD_DIR|BUILD_ROOT|CONFIGURATION_BUILD_DIR|DSTROOT)=(.*)", re.S)
COLLAPSE = re.compile(r"^(/.*?)/Build/(?:Products|Intermediates\.noindex)(?:/|$)")
PLACEHOLDER = "{isolated}"
PREFIX = "build-resources-"
FD_BASE = 100  # Stay clear of low descriptors that project scripts reuse.


# Paths -----------------------------------------------------------------

def canonical(path, base=None):
    path = os.fspath(path)
    if base is not None and not os.path.isabs(path):
        path = os.path.join(base, path)
    real = os.path.realpath(path)
    firmlink = "/System/Volumes/Data"
    if sys.platform == "darwin" and real.startswith(firmlink + "/"):
        real = real[len(firmlink):]
    return real


def key(path):
    """Compare conservatively: case and Unicode form may not distinguish files."""
    folded = unicodedata.normalize("NFD", path).casefold()
    return unicodedata.normalize("NFD", folded).rstrip("/") or "/"


def inside(child, parent):
    child, parent = key(child), key(parent)
    return child == parent or child.startswith(parent.rstrip("/") + "/")


def overlaps(a, b):
    return inside(a, b) or inside(b, a)


def resource(path, source, certain, inferred=False):
    return {"path": path, "source": source, "certain": certain, "inferred": inferred}


def values(args, *names):
    found = []
    for n, arg in enumerate(args):
        if arg == "--":
            break
        for name in names:
            if arg == name and n + 1 < len(args):
                found.append(args[n + 1])
            elif arg.startswith(name + "="):
                found.append(arg[len(name) + 1:])
    return found


def locate(argv):
    """Return (kind, first option index, subcommand) for directly invoked tools."""
    i = 0
    if argv and os.path.basename(argv[0]) == "xcrun":
        i = 1
        while i < len(argv) and argv[i].startswith("-"):
            i += 2 if argv[i] in ("-sdk", "--sdk", "-toolchain", "--toolchain") else 1
    if i >= len(argv):
        return None, 0, None
    name = os.path.basename(argv[i])
    if name == "xcodebuild":
        return "xcode", i + 1, None
    if name == "swift" and i + 1 < len(argv) and argv[i + 1] in ("build", "test", "run", "package"):
        return "swiftpm", i + 2, argv[i + 1]
    if name in BUILD_TOOLS:
        return "swiftpm", i + 1, name[len("swift-"):]
    return None, 0, None


# Xcode ------------------------------------------------------------------

def container(args, cwd):
    for flag in ("-workspace", "-project"):
        given = values(args, flag)
        if given:
            return canonical(given[-1], cwd)
    try:
        entries = sorted(os.listdir(cwd))
    except OSError:
        return None
    found = [e for e in entries if e.endswith((".xcworkspace", ".xcodeproj"))]
    if len(found) == 1:
        return canonical(found[0], cwd)
    if not found and os.path.isfile(os.path.join(cwd, "Package.swift")):
        return canonical(cwd)
    return None


def workspace_location(project, problems):
    if project.endswith(".xcworkspace"):
        workspace = project
    elif project.endswith(".xcodeproj"):
        workspace = os.path.join(project, "project.xcworkspace")
    else:
        workspace = os.path.join(project, ".swiftpm", "xcode", "package.xcworkspace")
    file = os.path.join(workspace, "xcuserdata", getpass.getuser() + ".xcuserdatad",
                        "WorkspaceSettings.xcsettings")
    try:
        with open(file, "rb") as stream:
            data = plistlib.load(stream)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    style, location = data.get("DerivedDataLocationStyle"), data.get("DerivedDataCustomLocation")
    if not isinstance(location, str) or not location:
        return None
    if style == "AbsolutePath":
        return canonical(os.path.expanduser(location))
    if style == "WorkspaceRelativePath":
        if project.endswith((".xcworkspace", ".xcodeproj")):
            return canonical(location, os.path.dirname(project))
        problems.append("package workspace-relative DerivedData: pass --path or --settings")
    return None


_PREFERENCE = []


def xcode_preference():
    if not _PREFERENCE:
        value = None
        if sys.platform == "darwin":
            try:
                result = subprocess.run(["defaults", "read", "com.apple.dt.Xcode",
                                         "IDECustomDerivedDataLocation"],
                                        capture_output=True, text=True, timeout=5)
                value = result.stdout.strip() if result.returncode == 0 else None
            except (OSError, subprocess.SubprocessError):
                pass
        _PREFERENCE.append(value or None)
    return _PREFERENCE[0]


def xcode_base(args, project, problems):
    """Return (base, source) for the DerivedData root Xcode would use."""
    override = [a.split("=", 1)[1] for a in args if a.startswith("-IDECustomDerivedDataLocation=")]
    location, source = (override[-1], "argument -IDECustomDerivedDataLocation") if override \
        else (xcode_preference(), "Xcode preference")
    if location:
        location = os.path.expanduser(location)
        if os.path.isabs(location):
            return canonical(location), source
        if project:
            return canonical(location, os.path.dirname(project)), source + " (relative)"
        problems.append("relative DerivedData preference without a project")
        return None, None
    if sys.platform != "darwin":
        return None, None
    return canonical(os.path.expanduser("~/Library/Developer/Xcode/DerivedData")), "Xcode default"


def match_project(base, project):
    wanted = {key(project), key(os.path.join(project, ".swiftpm", "xcode", "package.xcworkspace"))}
    found = []
    try:
        entries = list(os.scandir(base))
    except OSError:
        return None
    for entry in entries:
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
            with open(os.path.join(entry.path, "info.plist"), "rb") as stream:
                workspace = plistlib.load(stream).get("WorkspacePath")
        except (OSError, ValueError, AttributeError, plistlib.InvalidFileException):
            continue
        if isinstance(workspace, str) and key(canonical(workspace)) in wanted:
            found.append(canonical(entry.path))
    return found[0] if len(found) == 1 else None


def resolve_xcode(args, cwd, problems):
    found = []
    project = container(args, cwd)
    derived = values(args, "-derivedDataPath")
    if len(derived) > 1:
        problems.append("repeated -derivedDataPath")
    for arg in args:
        match = SETTING.fullmatch(arg)
        if match:
            name, value = match.groups()
            if "$" in value or not os.path.isabs(value):
                problems.append(f"{name} needs --settings or --path")
            else:
                found.append(resource(canonical(value), "argument " + name, True))
    for value in values(args, "-clonedSourcePackagesDirPath"):
        found.append(resource(canonical(value, cwd), "argument -clonedSourcePackagesDirPath", True))
    if derived:
        found.append(resource(canonical(derived[-1], cwd), "argument -derivedDataPath", True))
        return found, project
    if not values(args, "-scheme") and "-xctestrun" not in args:
        return found, project  # Target builds use project build settings.
    custom = workspace_location(project, problems) if project else None
    if custom:
        found.append(resource(custom, "workspace settings", False, True))
        return found, project
    base, source = xcode_base(args, project, problems)
    if base:
        matched = match_project(base, project) if project else None
        found.append(resource(matched, "DerivedData folder for project", True, True) if matched
                     else resource(base, source + ", project folder not matched", False, True))
    return found, project


# SwiftPM ----------------------------------------------------------------

def package_root(start):
    probe = start
    while True:
        if os.path.isfile(os.path.join(probe, "Package.swift")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            return start
        probe = parent


def resolve_swiftpm(args, sub, cwd, env):
    given = values(args, "--package-path", "--chdir", "-C")
    root = package_root(canonical(given[-1], cwd) if given else canonical(cwd))
    if env.get("SWIFTPM_BUILD_DIR") and not env.get("SWIFTPM_TESTS_MODULECACHE"):
        return [resource(canonical(env["SWIFTPM_BUILD_DIR"], cwd), "SWIFTPM_BUILD_DIR", True)], root
    default = resource(os.path.join(root, ".build"), "package default", True)
    scratch = values(args, "--scratch-path", "--build-path")
    if not scratch:
        return [default], root
    # `swift run` forwards later arguments to the product. Lock every candidate.
    chosen = scratch if sub == "run" else scratch[-1:]
    found = [resource(canonical(v, cwd), "argument --scratch-path", True) for v in chosen]
    return found + ([default] if sub == "run" else []), root


def resolve(argv, cwd, env):
    kind, start, sub = locate(argv)
    problems = []
    if kind == "xcode":
        found, project = resolve_xcode(argv[start:], cwd, problems)
    elif kind == "swiftpm":
        found, project = resolve_swiftpm(argv[start:], sub, cwd, env)
    else:
        found, project = [], None
    return {"kind": kind, "insert": start, "sub": sub, "resources": found,
            "problems": problems, "project": project}


def from_settings(file):
    """Read saved `xcodebuild -showBuildSettings -json` output."""
    with open(file, encoding="utf-8") as stream:
        data = json.load(stream)
    found = []
    for entry in data if isinstance(data, list) else []:
        settings = entry.get("buildSettings", {}) if isinstance(entry, dict) else {}
        for name in ("BUILD_DIR", "OBJROOT", "SYMROOT", "CONFIGURATION_BUILD_DIR"):
            value = settings.get(name)
            if isinstance(value, str) and os.path.isabs(value):
                match = COLLAPSE.match(value)
                found.append(resource(canonical(match[1] if match else value),
                                      "build setting " + name, True))
    if not found:
        raise ValueError("no absolute build locations in settings")
    return found


def unique(resources):
    out = []
    for item in resources:
        if not any(key(item["path"]) == key(o["path"]) for o in out):
            out.append(item)
    return out


def minimal(resources):
    out = []
    for item in sorted(resources, key=lambda r: len(key(r["path"]))):
        if not any(inside(item["path"], o["path"]) for o in out):
            out.append(item)
    return out


# Locks ------------------------------------------------------------------

def lock_dir(option):
    if option:
        return os.path.abspath(option)
    if os.environ.get("BUILD_RESOURCES_LOCK_DIR"):
        return os.path.abspath(os.environ["BUILD_RESOURCES_LOCK_DIR"])
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/build-swift-apps/locks")
    state = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(state, "build-swift-apps", "locks")


def plan(directory, targets, isolated=None):
    """Exclusive on each target, shared on ancestors, so nested paths conflict."""
    entries = {}
    for path in targets:
        entries[key(path)] = (path, True)
        parent = os.path.dirname(path)
        while parent != os.path.dirname(parent):
            entries.setdefault(key(parent), (parent, False))
            parent = os.path.dirname(parent)
    for name, (path, exclusive) in list(entries.items()):
        digest = hashlib.sha256(name.encode("utf-8", "surrogateescape")).hexdigest()[:40]
        entries[name] = (path, exclusive, os.path.join(directory, digest + ".lock"))
    ordered = [entries[name] for name in sorted(entries)]
    if isolated:
        ordered.append((isolated, True, os.path.join(isolated, ".lock")))
    return ordered


def lock_one(file, exclusive, create):
    flags = os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(file, flags | (os.O_CREAT if create else 0), 0o600)
    except FileNotFoundError:
        return None
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        if os.fstat(fd).st_ino != os.stat(file).st_ino:
            raise BlockingIOError  # Replaced while locking; retry.
        high = fcntl.fcntl(fd, fcntl.F_DUPFD, FD_BASE)
        os.set_inheritable(high, False)
    except (BlockingIOError, FileNotFoundError):
        os.close(fd)
        return False
    os.close(fd)
    return high


def try_locks(entries, create=True):
    held = []
    for path, exclusive, file in entries:
        fd = lock_one(file, exclusive, create)
        if fd is False:
            for item in held:
                os.close(item)
            return None, {"path": path, "file": file, "exclusive": exclusive}
        if fd is not None:
            held.append(fd)
    return held, None


def read_record(file):
    try:
        with open(file, encoding="utf-8") as stream:
            record = json.load(stream)
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    alive = []
    for pid in (record.get("pid"), record.get("child")):
        if isinstance(pid, int) and pid > 0:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except PermissionError:
                alive.append(pid)
            except OSError:
                pass
    record["alive"] = alive
    return record


def blocker_report(blocker):
    found = {"path": blocker["path"], "via": "same or parent path" if not blocker["exclusive"]
             else "same or nested path", "last_holder": read_record(blocker["file"])}
    if blocker["exclusive"]:
        # A nested holder records only its own path. Name live ones below this path.
        nested = []
        for file in glob.glob(os.path.join(os.path.dirname(blocker["file"]), "*.lock")):
            record = read_record(file)
            if record and record["alive"] and isinstance(record.get("path"), str) \
                    and inside(record["path"], blocker["path"]) and file != blocker["file"]:
                nested.append({"path": record["path"], "alive": record["alive"]})
        if nested:
            found["nested_holders"] = nested[:8]
    return found


def write_record(fd, record):
    data = json.dumps(record).encode("utf-8")
    os.ftruncate(fd, 0)
    os.pwrite(fd, data, 0)


def probe(entries):
    held, blocker = try_locks(entries, create=False)
    if held is None:
        return {"state": "held", "blocker": blocker_report(blocker)}
    for fd in held:
        os.close(fd)
    return {"state": "free"}


# Processes --------------------------------------------------------------

def process_table():
    try:
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,uid=,comm="], capture_output=True,
                             text=True, timeout=10, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    table = {}
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[0].isdigit() and parts[1].isdigit():
            table[int(parts[0])] = {"ppid": int(parts[1]), "uid": int(parts[2]) if parts[2].isdigit() else -1,
                                    "name": os.path.basename(parts[3].strip())}
    return table


def process_argv(pid):
    try:
        if sys.platform.startswith("linux"):
            with open(f"/proc/{pid}/cmdline", "rb") as stream:
                raw = stream.read()
            return [os.fsdecode(a) for a in raw.rstrip(b"\0").split(b"\0")] if raw else None
        if sys.platform == "darwin":
            libc = ctypes.CDLL(None, use_errno=True)
            mib = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
            size = ctypes.c_size_t(0)
            if libc.sysctl(mib, 3, None, ctypes.byref(size), None, ctypes.c_size_t(0)):
                return None
            buffer = ctypes.create_string_buffer(size.value)
            if libc.sysctl(mib, 3, buffer, ctypes.byref(size), None, ctypes.c_size_t(0)):
                return None
            raw = buffer.raw[:size.value]
            argc = int.from_bytes(raw[:4], sys.byteorder)
            rest = raw[4:]
            rest = rest[rest.index(b"\0"):].lstrip(b"\0")
            return [os.fsdecode(a) for a in rest.split(b"\0")[:argc]]
    except (OSError, ValueError, AttributeError):
        return None
    return None


def open_paths(pids):
    """Return {pid: (cwd, [paths])} and whether every lookup worked."""
    found = {pid: [None, []] for pid in pids}
    if not pids:
        return found, True
    if sys.platform.startswith("linux"):
        complete = True
        for pid in pids:
            try:
                found[pid][0] = os.readlink(f"/proc/{pid}/cwd")
                for fd in os.listdir(f"/proc/{pid}/fd"):
                    try:
                        found[pid][1].append(os.readlink(f"/proc/{pid}/fd/{fd}"))
                    except OSError:
                        pass
            except OSError:
                complete = False
        return found, complete
    lsof = shutil.which("lsof") or "/usr/sbin/lsof"
    try:
        result = subprocess.run([lsof, "-nP", "-w", "-F", "pfn", "-p", ",".join(map(str, pids))],
                                capture_output=True, text=True, errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return found, False
    # Exit 1 also covers a process that exited. Trust only pids lsof reported.
    seen = set()
    pid = fd = None
    for line in result.stdout.splitlines():
        tag, value = line[:1], line[1:]
        if tag == "p":
            pid = int(value) if value.isdigit() and int(value) in found else None
            seen.add(pid)
        elif tag == "f":
            fd = value
        elif tag == "n" and pid in found and value.startswith("/"):
            if fd == "cwd":
                found[pid][0] = value
            else:
                found[pid][1].append(value)
    return found, result.returncode in (0, 1) and seen >= set(pids)


def lineage(table, pid):
    chain = []
    while pid in table and pid not in chain and pid > 1:
        chain.append(pid)
        pid = table[pid]["ppid"]
    return chain


def scan(targets, holders=()):
    """Snapshot of build tools and IDE services using or possibly using targets."""
    table = process_table()
    if table is None:
        return [], "unavailable"
    names = BUILD_TOOLS | SERVICES | IDE
    skip = set(lineage(table, os.getpid()))
    # Only the current user's processes are observable without elevated access.
    candidates = [p for p, info in table.items()
                  if info["name"] in names and info["uid"] == os.getuid() and p not in skip]
    paths, complete = open_paths(candidates)
    users = []
    for pid in candidates:
        info = table[pid]
        cwd, files = paths.get(pid, (None, []))
        hits = [t for t in targets if any(inside(f, t["path"]) for f in files)]
        # Xcode and SwiftPM keep build.db open while building. Two writers fail.
        database = any(os.path.basename(f).startswith("build.db") and inside(f, t["path"])
                       for f in files for t in hits)
        evidence, certain = "open build database" if database else "open files", True
        if not hits and info["name"] in BUILD_TOOLS:
            argv = process_argv(pid)
            if not argv or not cwd:
                evidence, certain, hits = "unreadable process", False, list(targets)
            else:
                evidence = "arguments"
                found = resolve(argv, cwd, {})["resources"]
                hits = [t for t in targets if any(overlaps(r["path"], t["path"]) for r in found)]
                used = [r for r in found if any(overlaps(r["path"], t["path"]) for t in hits)]
                certain = all(r["certain"] for r in used + hits)
                if not found:
                    evidence, certain, hits = "path not resolved", False, list(targets)
        if not hits:
            continue
        role = "build" if info["name"] in BUILD_TOOLS else "service" if info["name"] in SERVICES else "ide"
        orphan_service = role == "service" and info["ppid"] == 1
        users.append({
            "pid": pid, "name": info["name"], "role": role,
            "evidence": evidence, "certain": certain, "paths": [t["path"] for t in hits],
            "cooperative": bool(set(lineage(table, pid)) & set(holders)),
            "blocking": certain and (role == "build" or orphan_service or database),
        })
    return users, "ok" if complete else "partial"


# Reporting helpers ------------------------------------------------------

def free_bytes(path):
    probe_path = path
    while not os.path.exists(probe_path) and os.path.dirname(probe_path) != probe_path:
        probe_path = os.path.dirname(probe_path)
    try:
        return shutil.disk_usage(probe_path).free
    except OSError:
        return None


def usage(path, seconds):
    deadline = time.monotonic() + seconds
    total, seen, stack = 0, set(), [path]
    complete = True
    while stack:
        if time.monotonic() > deadline:
            return {"bytes": total, "complete": False}
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            complete = False
            continue
        for entry in entries:
            if time.monotonic() > deadline:
                return {"bytes": total, "complete": False}
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                complete = False
                continue
            if info.st_nlink > 1 and not entry.is_dir(follow_symlinks=False):
                if (info.st_dev, info.st_ino) in seen:
                    continue
                seen.add((info.st_dev, info.st_ino))
            total += getattr(info, "st_blocks", 0) * 512 or info.st_size
            if entry.is_dir(follow_symlinks=False):
                stack.append(entry.path)
    return {"bytes": total, "complete": complete}


def signature(kind, project, env):
    sig = {"tool": kind, "project": project}
    developer = env.get("DEVELOPER_DIR")
    if not developer and sys.platform == "darwin":
        try:
            developer = subprocess.run(["xcode-select", "-p"], capture_output=True, text=True,
                                       timeout=5).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            developer = None
    if developer:
        sig["developer_dir"] = canonical(developer)
        try:
            with open(os.path.join(developer, "..", "version.plist"), "rb") as stream:
                sig["xcode_build"] = plistlib.load(stream).get("ProductBuildVersion")
        except (OSError, ValueError, plistlib.InvalidFileException):
            pass
    if env.get("TOOLCHAINS"):
        sig["toolchains"] = env["TOOLCHAINS"]
    swift = shutil.which("swift", path=env.get("PATH"))
    if kind == "swiftpm" and swift:
        sig["swift"] = canonical(swift)
    return sig


def compare(record, sig):
    previous = (record or {}).get("signature")
    if not isinstance(previous, dict):
        return {"state": "unrecorded"}
    changed = sorted(k for k in set(previous) | set(sig) if previous.get(k) != sig.get(k))
    return {"state": "changed", "changed": changed} if changed else {"state": "same"}


def emit(report, stream):
    print(json.dumps(report, sort_keys=True), file=stream, flush=True)


def leftovers():
    found = []
    for path in sorted(glob.glob(os.path.join(tempfile.gettempdir(), PREFIX + "*"))):
        if os.path.isdir(path) and not os.path.islink(path):
            state = probe([(path, True, os.path.join(path, ".lock"))])["state"] if fcntl else "unknown"
            found.append({"path": path, "lock": state})
    return found


# Commands ---------------------------------------------------------------

def gather(options, command, env):
    cwd = os.getcwd()
    info = resolve(command, cwd, env) if command else \
        {"kind": None, "insert": 0, "sub": None, "resources": [], "problems": [], "project": None}
    chosen = [resource(canonical(p), "--path", True) for p in options.path]
    if options.settings:
        chosen += from_settings(options.settings)
    if chosen:
        info["problems"] = []
        chosen += [r for r in info["resources"] if not r["inferred"]]
    else:
        chosen = info["resources"]
    for item in chosen:
        if key(item["path"]) == "/":
            raise ValueError("refusing the filesystem root")
    info["targets"] = unique(chosen)
    return info


def cmd_inspect(options, command):
    env = dict(os.environ)
    info = gather(options, command, env)
    targets = info["targets"]
    if not targets and not command:
        base, source = xcode_base([], None, info["problems"])
        if base:
            targets = [resource(base, source, False, True)]
    sig = signature(info["kind"], info["project"], env) if command else None
    directory = lock_dir(options.lock_dir)
    holders, report = [], []
    for item in targets:
        entry = dict(item, exists=os.path.isdir(item["path"]), free_bytes=free_bytes(item["path"]))
        if options.usage and entry["exists"]:
            entry["usage"] = usage(item["path"], options.usage_seconds)
        entries = plan(directory, [item["path"]])
        lock = entry["lock"] = probe(entries)
        record = read_record(entries[-1][2])  # The target sorts after its ancestors.
        if lock["state"] == "held":
            last = lock["blocker"].get("last_holder") or {}
            holders += last.get("alive", [])
        if sig:
            entry["reuse"] = compare(record, sig)
        report.append(entry)
    users, status = scan(targets, holders) if options.processes and targets else ([], "skipped")
    emit({"kind": info["kind"], "paths": report, "problems": info["problems"], "processes": users,
          "process_scan": status, "isolated_leftovers": leftovers(),
          "scope": "advisory locks for this helper only; process data is a snapshot"}, sys.stdout)
    return 0


def isolate(command, info, root):
    """Return the command and environment changes for a private build location."""
    if info["kind"] == "xcode":
        args = command[info["insert"]:]
        if values(args, "-derivedDataPath") or any(SETTING.fullmatch(a) for a in args):
            raise ValueError("--isolated conflicts with explicit build locations")
        path = os.path.join(root, "DerivedData")
        return command[:info["insert"]] + ["-derivedDataPath", path] + command[info["insert"]:], path
    if info["kind"] == "swiftpm":
        if values(command[info["insert"]:], "--scratch-path", "--build-path"):
            raise ValueError("--isolated conflicts with --scratch-path")
        path = os.path.join(root, "scratch")
        return command[:info["insert"]] + ["--scratch-path", path] + command[info["insert"]:], path
    if any(PLACEHOLDER in a for a in command):
        path = os.path.join(root, "build")
        return [a.replace(PLACEHOLDER, path) for a in command], path
    raise ValueError(f"use xcodebuild, swift build/test/run or pass {PLACEHOLDER} to the runner")


class Signals:
    def __init__(self):
        self.received = None
        self.child = None
        self.previous = {}

    def install(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(sig) is not signal.SIG_IGN:
                self.previous[sig] = signal.signal(sig, self.handle)

    def restore(self):
        for sig, handler in self.previous.items():
            signal.signal(sig, handler)

    def handle(self, sig, _frame):
        self.received = sig
        if self.child is not None and not (sig == signal.SIGINT and foreground()):
            try:
                self.child.send_signal(sig)
            except OSError:
                pass


def foreground():
    """A terminal Ctrl-C already reaches the child in the same process group."""
    try:
        return os.tcgetpgrp(sys.stdin.fileno()) == os.getpgrp()
    except (OSError, ValueError):
        return False


def release(fds):
    # Close without LOCK_UN: a surviving child keeps the lock it inherited.
    for fd in fds:
        os.close(fd)


def cleanup(root, identity, grace):
    deadline = time.monotonic() + grace
    lock_file = os.path.join(root, ".lock")
    while True:
        fd = lock_one(lock_file, True, False)
        users = [] if fd is False else \
            [u for u in scan([resource(root, "isolated", True)])[0] if u["certain"]]
        if fd is not False and not users:
            break
        if fd:
            os.close(fd)
        if time.monotonic() >= deadline:
            return "retained: still in use"
        time.sleep(0.2)
    try:
        info = os.lstat(root)
        if (info.st_dev, info.st_ino) != identity:
            return "retained: path changed"
        shutil.rmtree(root)
        return "removed"
    except OSError as error:
        return "retained: " + (error.strerror or "cleanup failed")
    finally:
        if fd:
            os.close(fd)


def cmd_run(options, command):
    env = dict(os.environ)
    signals = Signals()
    info = gather(options, command, env)
    directory = lock_dir(options.lock_dir)
    os.makedirs(directory, mode=0o700, exist_ok=True)  # Fail before creating anything else.
    root = isolated_path = identity = None
    if options.isolated:
        root = tempfile.mkdtemp(prefix=PREFIX)
        identity = (os.lstat(root).st_dev, os.lstat(root).st_ino)
        try:
            command, isolated_path = isolate(command, info, root)
        except ValueError:
            os.rmdir(root)
            raise
        env.pop("SWIFTPM_BUILD_DIR", None)
        info["targets"] = [t for t in info["targets"] if t["source"] not in
                           ("package default", "SWIFTPM_BUILD_DIR") and not t["inferred"]]
    elif info["problems"]:
        raise ValueError("; ".join(info["problems"]))
    elif not info["targets"]:
        raise ValueError("no build location found: pass --path, --settings or --isolated")
    targets = info["targets"]
    report = {"status": "busy", "started": False, "kind": info["kind"],
              "paths": [{k: t[k] for k in ("path", "source", "certain")} for t in targets]}
    if isolated_path:
        report["isolated"] = {"path": isolated_path}
    sig = signature(info["kind"], info["project"], env)
    entries = plan(directory, [t["path"] for t in minimal(targets)], root)
    signals.install()
    fds = []
    began = time.monotonic()
    try:
        for path in [t["path"] for t in targets] + ([root] if root else []):
            free = free_bytes(path)
            if options.min_free_gib is not None and free is not None and free < options.min_free_gib * 2 ** 30:
                report.update(status="low-space", free_bytes=free, low_path=path)
                return BUSY
        deadline = began + max(options.wait, 0.3)
        announced = False
        while True:
            held, blocker = try_locks(entries)
            if held is not None:
                fds = held
                users, status = scan(targets)
                report["process_scan"] = status
                outside = [u for u in users if u["blocking"]]
                report["processes"] = users
                if not outside or options.allow_outside:
                    break
                release(fds)
                fds = []
                report["status"] = "outside-user"
            else:
                report.update(status="busy", blocker=blocker_report(blocker))
            if not announced:
                emit({"status": "waiting", "reason": report["status"], "wait_seconds": options.wait},
                     sys.stderr)
                announced = True
            if signals.received or time.monotonic() >= deadline:
                if signals.received:
                    report["status"] = "interrupted"
                    return 128 + signals.received
                return BUSY
            time.sleep(0.2 if report["status"] == "busy" else 1.0)
        report.pop("blocker", None)
        if signals.received:
            report["status"] = "interrupted"
            return 128 + signals.received
        record = {"pid": os.getpid(), "child": None, "uid": os.getuid(), "started": int(time.time()),
                  "tool": os.path.basename(command[0]), "signature": sig, "isolated": bool(root)}
        reuse = {}
        for fd, entry in zip(fds, entries):
            if entry[1]:
                reuse[entry[0]] = compare(read_record(entry[2]), sig)
                write_record(fd, dict(record, path=entry[0]))
        report["reuse"] = reuse
        report["waited_seconds"] = round(time.monotonic() - began, 1)
        try:
            child = subprocess.Popen(command, env=env, pass_fds=fds)
        except OSError as error:
            report["status"] = "not-started"
            report["error"] = error.strerror
            return 126 if isinstance(error, PermissionError) else 127
        signals.child = child
        report["started"] = True
        if signals.received:
            signals.handle(signals.received, None)
        record["child"] = child.pid
        for fd, entry in zip(fds, entries):
            if entry[1]:
                write_record(fd, dict(record, path=entry[0]))
        returncode = child.wait()
        code = returncode if returncode >= 0 else 128 - returncode
        report.update(status="completed", exit=code)
        return code
    finally:
        release(fds)
        if root:
            volume = os.path.dirname(root)
            before = free_bytes(volume)
            status = cleanup(root, identity, options.cleanup_grace if report["started"] else 0)
            after = free_bytes(volume)
            report["isolated"].update(cleanup=status, free_before_cleanup=before,
                                      free_after_cleanup=after)
            if before is not None and after is not None:
                report["isolated"]["free_delta_bytes"] = after - before
        signals.restore()
        emit(report, sys.stderr)


def nonnegative(text):
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError("use a finite value of at least 0")
    return value


def main(argv):
    split = argv.index("--") if "--" in argv else len(argv)
    command = argv[split + 1:]
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--path", action="append", default=[],
                        help="DerivedData, scratch or other build directory (repeatable)")
    common.add_argument("--settings", help="saved xcodebuild -showBuildSettings -json output")
    common.add_argument("--lock-dir", help="private lock directory shared by cooperating runs")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    inspect = sub.add_parser("inspect", parents=[common], allow_abbrev=False,
                             help="report paths, space, locks and processes; append -- COMMAND")
    inspect.add_argument("--usage", action="store_true", help="measure allocated size (bounded)")
    inspect.add_argument("--usage-seconds", type=nonnegative, default=5.0)
    inspect.add_argument("--no-processes", dest="processes", action="store_false")
    run = sub.add_parser("run", parents=[common], allow_abbrev=False,
                         help="lock the paths and run -- COMMAND, returning its status")
    run.add_argument("--isolated", action="store_true", help="use a new temporary path, then remove it")
    run.add_argument("--wait", type=nonnegative, default=60.0, help="seconds to wait for contention")
    run.add_argument("--min-free-gib", type=nonnegative, help="refuse to start below this free space")
    run.add_argument("--allow-outside", action="store_true",
                     help="start despite a build tool outside this helper on the path")
    run.add_argument("--cleanup-grace", type=nonnegative, default=10.0,
                     help="seconds to wait for isolated users to exit before removal")
    options = parser.parse_args(argv[:split])
    if fcntl is None:
        print("build_resources: requires macOS or Linux", file=sys.stderr)
        return 2
    if options.action == "run" and (not command or not command[0]):
        parser.error("expected -- COMMAND [ARG ...]")
    try:
        if options.action == "inspect":
            return cmd_inspect(options, command)
        return cmd_run(options, command)
    except (ValueError, OSError) as error:
        print(f"build_resources: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
