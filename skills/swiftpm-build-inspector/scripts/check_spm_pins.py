#!/usr/bin/env python3

"""List Xcode branch requirements offline. Optionally query Git tags."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


_PKG_REF_RE = re.compile(
    r"(/\*\s*XCRemoteSwiftPackageReference\s+\"(?P<name>[^\"]+)\"\s*\*/\s*=\s*\{[^}]*?"
    r"repositoryURL\s*=\s*(?:\"(?P<quoted_url>[^\"]+)\"|(?P<url>[^\s;]+))[^}]*?"
    r"requirement\s*=\s*\{(?P<req>[^}]*)\})",
    re.DOTALL,
)

_KIND_RE = re.compile(r"kind\s*=\s*(\w+)\s*;")
_BRANCH_RE = re.compile(r'branch\s*=\s*(?:"([^"]+)"|([^\s;]+))\s*;')


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-tags", action="store_true", help="Contact each branch dependency's Git remote")
    parser.add_argument(
        "--project",
        required=True,
        help="Path to the .xcodeproj directory",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )
    return parser.parse_args()


def find_branch_pins(pbxproj: str) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = []
    for match in _PKG_REF_RE.finditer(pbxproj):
        name = match.group("name")
        url = match.group("quoted_url") or match.group("url")
        req = match.group("req")
        kind_match = _KIND_RE.search(req)
        if not kind_match:
            continue
        kind = kind_match.group(1)
        if kind != "branch":
            continue
        branch_match = _BRANCH_RE.search(req)
        branch = (branch_match.group(1) or branch_match.group(2)) if branch_match else "unknown"
        results.append({"name": name, "url": url, "branch": branch})
    return results


def read_pins(project: Path) -> List[Dict[str, str]]:
    legacy = project / "project.pbxproj"
    modern = project / "project.xcproj"
    if legacy.is_file() == modern.is_file():
        raise ValueError("Expected exactly one project.xcproj or project.pbxproj")
    if legacy.is_file():
        return find_branch_pins(legacy.read_text(encoding="utf-8"))
    try:
        data = json.loads(modern.read_bytes())
    except ValueError:
        # Xcode writes trailing commas. Let Apple parse extended JSON on the Mac.
        if sys.platform != "darwin":
            raise ValueError("Extended JSON needs macOS plutil. Run on the build Mac.") from None
        proc = subprocess.run(["/usr/bin/plutil", "-convert", "json", "-o", "-", str(modern.resolve())],
                              capture_output=True, timeout=15)
        if proc.returncode:
            raise ValueError("Cannot parse project.xcproj. Inspect with xcrun xcodeproj pkg list.")
        data = json.loads(proc.stdout)
    if not isinstance(data, dict) or not isinstance(data.get("packages", []), list):
        raise ValueError("Invalid Xcode project or package list")
    pins = []
    for package in data.get("packages", []):
        if not isinstance(package, dict) or not isinstance(package.get("kind"), str):
            raise ValueError("Invalid package reference")
        if package["kind"] != "remote":
            continue
        url, version = package.get("repository"), package.get("version")
        if not isinstance(url, str) or not url or not isinstance(version, dict):
            raise ValueError("Invalid remote package reference")
        if "branch" in version:
            branch = version["branch"]
            if not isinstance(branch, str) or not branch:
                raise ValueError("Invalid branch requirement")
            name = url.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
            pins.append(dict(name=name, url=url, branch=branch))
    return pins


def check_tags(url: str) -> List[str]:
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--tags", "--refs", "--", url],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("git ls-remote timed out") from error
    except OSError as error:
        raise RuntimeError(f"Could not run git ls-remote: {error.strerror}") from error
    if result.returncode != 0:
        raise RuntimeError(f"git ls-remote failed (exit {result.returncode})")

    prefix = "refs/tags/"
    return [
        ref[len(prefix):]
        for line in result.stdout.splitlines()
        if (ref := line.partition("\t")[2]).startswith(prefix)
    ]


def main() -> int:
    args = parse_args()
    try:
        pins = read_pins(Path(args.project))
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"Could not inspect project: {error}", file=sys.stderr)
        return 1

    if not pins and not args.json:
        print("No branch-pinned SPM dependencies found.")
        return 0

    results: List[Dict] = []
    for pin in pins:
        if not args.check_tags:
            results.append({**pin, "tags_available": None, "tags": None})
            continue
        try:
            tags = check_tags(pin["url"])
        except RuntimeError as error:
            results.append({**pin, "tags_available": None, "tags": None, "error": str(error)})
        else:
            results.append({**pin, "tags_available": bool(tags), "tags": tags})

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            label = f"{r['name']}: branch={r['branch']}"
            if not args.check_tags:
                print(label)
            elif "error" in r:
                print(f"{label}: {r['error']}", file=sys.stderr)
            elif r["tags"]:
                print(f"{label}: {len(r['tags'])} tags (e.g. {', '.join(r['tags'][:5])})")
            else:
                print(f"{label}: no tags")

    return 1 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
