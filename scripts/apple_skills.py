"""Compare or install selected Xcode skills for the current Codex user."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SPECIALISTS = (
    "app-resizability", "swiftui-specialist", "swiftui-whats-new-27",
    "app-intents-specialist", "app-intents-whats-new-27", "xctrace", "modernize-tests",
)
DEVICE = "device-interaction"


def fingerprint(root):
    """Cover every regular file, ignoring only frontmatter key order in Xcode exports."""
    entries = {}
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"Expected a skill directory for {root.name}")
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"Unsafe file in {root.name}")
        if path.is_dir():
            entries[path.relative_to(root).as_posix() + "/"] = "dir"
            continue
        data = path.read_bytes()
        key = path.relative_to(root).as_posix()
        if key == "SKILL.md":
            start, sep, rest = data.partition(b"\n")
            header, end, body = rest.partition(b"\n---\n")
            lines = header.splitlines()
            if (start != b"---" or not sep or not end or not body.strip()
                    or len(lines) != 2 or not any(
                        line in (b"name: " + root.name.encode(), b'name: "' + root.name.encode() + b'"')
                        for line in lines)
                    or not any(line.startswith(b"description: ") and line[13:].strip() for line in lines)):
                raise ValueError(f"Invalid metadata for {root.name}")
            data = b"\n".join(sorted(lines)) + b"\n---\n" + body
        entries[key] = hashlib.sha256(data).hexdigest()
    if "SKILL.md" not in entries:
        raise ValueError(f"No SKILL.md for {root.name}")
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()


def sync(export, home, version, names, apply):
    skills = home / "skills"
    state = home / "build-swift-apps"
    if export.is_symlink() or skills.is_symlink() or state.is_symlink():
        raise ValueError("Refusing a linked export, skills or receipt directory")
    plan = []
    for name in names:
        source = export / name
        fingerprint(source)
        # Keep Apple's files intact. Opt the seven reference skills out of auto-selection.
        if name != DEVICE:
            policy = source / "agents/openai.yaml"
            policy.parent.mkdir(exist_ok=True)
            with policy.open("x", encoding="utf-8") as stream:
                stream.write("policy:\n  allow_implicit_invocation: false\n")
        desired = fingerprint(source)
        dest = skills / name
        receipt = state / (name + ".json")
        if receipt.is_symlink():
            raise ValueError(f"Linked receipt for {name}")
        previous = json.loads(receipt.read_text(encoding="utf-8")) if receipt.exists() else {}
        if not isinstance(previous, dict):
            raise ValueError(f"Invalid receipt for {name}")
        existing = fingerprint(dest) if dest.exists() or dest.is_symlink() else None
        if existing == desired:
            recorded = previous.get("xcode") == version and previous.get("sha256") == desired
            action = "current" if recorded else "record"
        elif existing is None:
            action = "install"
        elif existing == previous.get("sha256"):
            action = "update"
        else:
            action = "preserve local copy"
        plan.append((name, action, existing, desired))
        print(f"{name}: {action}")
    if not apply:
        return int(any(action not in ("current", "record") for _, action, _, _ in plan))

    skills.mkdir(parents=True, exist_ok=True)
    state.mkdir(mode=0o700, exist_ok=True)
    for name, action, existing, desired in plan:
        if action in ("current", "preserve local copy"):
            continue
        dest = skills / name
        with tempfile.TemporaryDirectory(dir=state) as work:
            folder = Path(work)
            staged = folder / name
            backup = state / (name + ".recovery")
            if backup.exists() or backup.is_symlink():
                raise ValueError(f"Inspect interrupted update for {name} in {state}")
            receipt = folder / "receipt"
            receipt.write_text(json.dumps({"sha256": desired, "xcode": version}) + "\n", encoding="utf-8")
            if action != "record":
                shutil.copytree(export / name, staged)
                if fingerprint(staged) != desired:
                    raise ValueError(f"Export changed for {name}")
            if existing is not None and fingerprint(dest) != existing:
                raise ValueError(f"Concurrent changes to {name}")
            if action == "update":
                dest.rename(backup)
            try:
                if action != "record":
                    if dest.exists() or dest.is_symlink():
                        raise ValueError(f"Destination conflict for {name}")
                    staged.rename(dest)
                receipt.replace(state / (name + ".json"))
            except BaseException:
                if backup.exists() and not dest.exists():
                    backup.rename(dest)
                raise
            if backup.exists():
                shutil.rmtree(backup)
    return int(any(action == "preserve local copy" for _, action, _, _ in plan))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "install"))
    parser.add_argument("--skill", choices=(*SPECIALISTS, DEVICE), action="append")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    names = list(dict.fromkeys(args.skill or SPECIALISTS))
    try:
        version = subprocess.check_output(["xcodebuild", "-version"], text=True).strip()
        if not version.startswith("Xcode "):
            raise ValueError("Select full Xcode first")
        print(version)
        with tempfile.TemporaryDirectory() as work:
            export = Path(work) / "export"
            subprocess.run(["xcrun", "agent", "skills", "export", str(export)],
                           check=True, stdout=subprocess.DEVNULL)
            return sync(export, home, version, names, args.action == "install")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Apple skills: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
