#!/usr/bin/env python3
"""Check selected inputs and optionally build in an existing Mac checkout over SSH."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import subprocess
import sys
import tempfile


# The remote shell sees only this constant. Arguments and file names travel as
# JSON over stdin. Only these bundled Python modules go in the private directory.
BOOTSTRAP = """python3 -I -B -c '
import json, sys, tempfile
from pathlib import Path
request = json.load(sys.stdin)
with tempfile.TemporaryDirectory(prefix="swift-tools-") as directory:
    for name in ("remote_mac.py", "build_summary.py", "test_plan.py"):
        (Path(directory) / name).write_text(request["modules"][name], encoding="utf-8")
    sys.path.insert(0, directory)
    import remote_mac
    print(json.dumps(remote_mac.run_job(request["job"])))
'"""


def fingerprint(name):
    """Use the same relative file names and exact byte comparison on both hosts."""
    path = PurePosixPath(name)
    if (not path.parts or path.anchor or ".." in path.parts or "\\" in name
            or PureWindowsPath(name).drive or ":" in name or "\0" in name):
        raise ValueError("use a project-relative file with forward slashes")
    root = Path.cwd().resolve()
    file = root
    for part in path.parts:
        file = file / part
        if file.is_symlink():
            raise ValueError("select regular files without symlinks")
    if not file.resolve().is_relative_to(root):
        raise ValueError("file outside project")
    try:
        file.stat()
    except FileNotFoundError:
        return None
    if not file.is_file():
        raise ValueError("select regular files")
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_job(job):
    """Run on the Mac. Never construct commands from output or project contents."""
    if sys.platform != "darwin" or sys.version_info < (3, 9):
        return {"status": "blocked", "reason": "requires macOS and Python 3.9+"}
    try:
        os.chdir(Path(job["cwd"]).expanduser())
        if job["developer_dir"]:
            if not Path(job["developer_dir"]).is_dir():
                return {"status": "blocked", "reason": "missing developer directory"}
            os.environ["DEVELOPER_DIR"] = job["developer_dir"]
    except OSError:
        return {"status": "blocked", "reason": "check the Mac working directory and permissions"}

    failed = []
    for name, wanted in job["files"].items():
        try:
            actual = fingerprint(name)
            if actual == wanted:
                continue
            reason = "unexpected" if wanted is None else "missing" if actual is None else "different"
        except (OSError, ValueError, RuntimeError):
            reason = "unreadable or unsafe path"
        failed.append({"path": name, "reason": reason})
    if failed:
        return {"status": "blocked", "mismatches": failed[:8], "total": len(failed)}

    result = {"cwd": os.getcwd(), "checked": len(job["files"])}
    args = job["args"]
    if not args:
        return {**result, "status": "ready"}
    if job["plan"]:
        import test_plan
        parsed = test_plan.parse_args(args)
        directory = Path(tempfile.mkdtemp(prefix="swift-plan-")).resolve()
        report, code = test_plan.execute(test_plan.plan(parsed, directory), directory)
        return {**result, **report, "exit": code}

    import build_summary
    with tempfile.NamedTemporaryFile(prefix="swift-build-", suffix=".log", delete=False) as log:
        code = build_summary.run_command(args, log)
        testing = any(arg in {"test", "test-without-building"} for arg in args)
        return {**result, **build_summary.summarize(log, code, testing)}


def response_code(report, job):
    """Only accept a complete response for the requested kind of work."""
    if not isinstance(report, dict):
        return None
    status = report.get("status")
    if status == "blocked":
        return 4
    if (type(report.get("checked")) is not int or report["checked"] != len(job["files"])
            or not str(report.get("cwd")).startswith("/")):
        return None
    if not job["args"]:
        return 0 if status == "ready" else None
    path = report.get("trace" if job["plan"] else "log")
    code = report.get("exit")
    if not str(path).startswith("/") or type(code) is not int or not 0 <= code <= 255:
        return None
    if code:
        return code if status in ("failed", "unknown") else None
    if status == "unknown":
        return 3
    if status == "tests-complete" or (not job["plan"] and status == "build-complete"):
        return 0
    return None


def dispatch(host, job, shared):
    modules = {p.name: p.read_text(encoding="utf-8") for p in
               (Path(__file__), shared / "build_summary.py", shared / "test_plan.py")}
    payload = json.dumps({"job": job, "modules": modules}).encode("ascii")
    cmd = ["ssh", "-T", "-a", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
           "-o", "ConnectTimeout=15", "--", host, BOOTSTRAP]
    try:
        proc = subprocess.run(cmd, input=payload, stdout=subprocess.PIPE)
    except OSError:
        return {"status": "transport-error", "reason": "could not start ssh"}, 255
    if proc.returncode:
        return {"status": "transport-error", "ssh_exit": proc.returncode}, 255
    try:
        report = json.loads(proc.stdout)
        code = response_code(report, job)
        if code is not None:
            return report, code
    except (ValueError, RecursionError):
        pass
    return {"status": "transport-error", "reason": "missing or invalid Mac response"}, 255


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     epilog="Append -- COMMAND [ARG ...] to run after the check.")
    parser.add_argument("--host", required=True, help="already configured SSH host alias")
    parser.add_argument("--cwd", required=True, help="absolute Mac project path or ~/path")
    parser.add_argument("--developer-dir", help="absolute DEVELOPER_DIR on the Mac for this run")
    parser.add_argument("--check", action="append", default=[], metavar="FILE",
                        help="compare a relative file from the local working directory (repeatable)")
    parser.add_argument("--absent", action="append", default=[], metavar="FILE",
                        help="verify a deleted file is absent in both directories (repeatable)")
    parser.add_argument("--plan", action="store_true", help="pass test_plan.py arguments after --")
    parser.add_argument("--dry-run", action="store_true", help="preview locally without SSH")
    split = argv.index("--") if "--" in argv else len(argv)
    options = parser.parse_args(argv[:split])
    for key in ("--host", "--cwd", "--developer-dir"):
        if sum(arg.partition("=")[0] == key for arg in argv[:split]) > 1:
            parser.error(f"{key} can only be supplied once")
    command = argv[split + 1:]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", options.host):
        parser.error("use an SSH host alias without user, port or options")
    if not options.cwd.startswith(("/", "~/")) or "\\" in options.cwd:
        parser.error("use an absolute Mac path or ~/path")
    if options.developer_dir is not None and not options.developer_dir.startswith("/"):
        parser.error("use an absolute developer directory")
    if split < len(argv) and (not command or not command[0].strip()):
        parser.error("expected a command after --")
    shared = Path(__file__).resolve().parents[3] / "shared"
    if options.plan:
        sys.path.insert(0, str(shared))
        import test_plan
        if test_plan.parse_args(command).dry_run:
            parser.error("place --dry-run before -- for a local preview")
    files = {}
    for item in options.check + options.absent:
        name = str(PurePosixPath(item))
        try:
            digest = fingerprint(name)
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(f"{name}: {exc}")
        if (digest is None) != (item in options.absent) or name in files:
            parser.error(f"check missing, present or duplicate file: {name}")
        files[name] = digest

    job = dict(cwd=options.cwd, developer_dir=options.developer_dir, files=files,
               plan=options.plan, args=command)
    if options.dry_run:
        print(json.dumps({**job, "files": options.check, "absent": options.absent,
                          "host": options.host, "status": "preview"}))
        return 0
    report, code = dispatch(options.host, job, shared)
    print(json.dumps(report))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
