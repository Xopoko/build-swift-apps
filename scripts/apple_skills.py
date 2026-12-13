"""Compare or install selected Xcode skills for the current Codex user."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SPECIALISTS = (
    "app-resizability", "swiftui-specialist", "swiftui-whats-new-27",
    "app-intents-specialist", "app-intents-whats-new-27", "xctrace", "modernize-tests",
    "building-document-based-swiftui-applications", "audit-xcode-security-settings",
    "adopt-c-bounds-safety",
)
DEVICE = "device-interaction"
KNOWN = (*SPECIALISTS, DEVICE)
POLICY_FILE = "agents/openai.yaml"
POLICY = b"policy:\n  allow_implicit_invocation: false\n"


def canonical_skill(data, name):
    """Sort whole Xcode metadata fields, retaining block contents and old receipt hashes."""
    header, end, body = data.removeprefix(b"---\n").partition(b"\n---\n")
    invalid = ValueError(f"Invalid metadata for {name}")
    if not data.startswith(b"---\n") or not end or not body.strip():
        raise invalid
    fields = {}
    key = None
    for line in header.decode("utf-8").split("\n"):
        if key and (line.startswith(" ") or not line):
            fields[key].append(line)
            continue
        key, sep, value = line.partition(":")
        if (not sep or not re.fullmatch(r"[A-Za-z_][\w-]*", key) or key in fields
                or (value and not value.startswith(" "))):
            raise invalid
        fields[key] = [line]

    def scalar(field):
        lines = fields.get(field, [""])
        value = lines[0].partition(":")[2].strip()
        if re.fullmatch(r"[|>][+-]?", value):
            return "\n".join(lines[1:]).strip()
        if len(lines) > 1 or value.startswith("#") or value.lower() in ("null", "~"):
            raise invalid
        if value.startswith(('"', "'")):
            if len(value) < 2 or value[-1] != value[0]:
                raise invalid
            return value[1:-1]
        return value

    if scalar("name") != name or not scalar("description").strip():
        raise invalid
    blocks = sorted("\n".join(lines) for lines in fields.values())
    return "\n".join(blocks).encode() + b"\n---\n" + body


def fingerprint(root, add_policy=False):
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
            data = canonical_skill(data, root.name)
        entries[key] = hashlib.sha256(data).hexdigest()
    if "SKILL.md" not in entries:
        raise ValueError(f"No SKILL.md for {root.name}")
    if add_policy:
        # Compare the installed layout without writing into the export.
        if POLICY_FILE in entries or "agents" in entries or POLICY_FILE + "/" in entries:
            raise ValueError(f"Existing agent metadata for {root.name} requires review")
        entries["agents/"] = "dir"
        entries[POLICY_FILE] = hashlib.sha256(POLICY).hexdigest()
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()


def sync(export, home, version, names, apply):
    skills = home / "skills"
    state = home / "build-swift-apps"
    if export.is_symlink() or skills.is_symlink() or state.is_symlink():
        raise ValueError("Refusing a linked export, skills or receipt directory")
    for child in sorted(export.iterdir()):
        if (child.name not in KNOWN and not child.is_symlink() and child.is_dir()
                and not (child / "SKILL.md").is_symlink() and (child / "SKILL.md").is_file()):
            print(f"New Xcode skill: {child.name!r} (unmanaged, review before use)")
    missing = [name for name in names if not (export / name).is_dir()]
    if missing:
        raise ValueError("Missing from Xcode export: " + ", ".join(missing))
    plan = []
    for name in names:
        desired = fingerprint(export / name, add_policy=name != DEVICE)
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
        label = "matches export (receipt absent or outdated)" if action == "record" and not apply else action
        print(f"{name}: {label}")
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
                if name != DEVICE:
                    policy = staged / POLICY_FILE
                    policy.parent.mkdir(exist_ok=True)
                    with policy.open("xb") as stream:
                        stream.write(POLICY)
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
    parser.add_argument("--skill", choices=KNOWN, action="append",
                        help="Select one skill (repeatable). Defaults to all reference guides.")
    parser.add_argument("--include-device", action="store_true",
                        help="Also compare or manage the separate device-interaction skill.")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    names = list(dict.fromkeys(args.skill or SPECIALISTS))
    if args.include_device and DEVICE not in names:
        names.append(DEVICE)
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
