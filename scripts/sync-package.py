#!/usr/bin/env python3
"""Project the portable plugin and skill tree into host-specific manifests."""

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def projections():
    plugin = read("plugin.json")
    del plugin["$schema"]
    interface = plugin.pop("extensions")["com.openai"]["interface"]
    yield ".codex-plugin/plugin.json", {
        **plugin, "skills": "./skills/", "mcpServers": "./.mcp.json", "interface": interface,
    }
    # The compatibility clients accept the same stdio object, without $schema.
    yield ".mcp.json", {"mcpServers": read("mcp.json")["mcpServers"]}

    skills = sorted(path.parent.relative_to(ROOT).as_posix()
                    for path in (ROOT / "skills").glob("*/SKILL.md"))
    skills.insert(0, skills.pop(skills.index("skills/build-swift-apps")))
    identity = {key: plugin[key] for key in ("name", "version", "description", "license")}
    metadata = {**identity, "author": plugin["author"], "repository": plugin["repository"]}

    claude = read(".claude-plugin/plugin.json")
    claude.update(plugin, displayName=interface["displayName"])
    yield ".claude-plugin/plugin.json", claude

    market = read(".claude-plugin/marketplace.json")
    market["version"] = plugin["version"]
    entry, = (item for item in market["plugins"] if item["name"] == plugin["name"])
    entry.update(metadata)
    yield ".claude-plugin/marketplace.json", market

    cursor = read(".cursor-plugin/plugin.json")
    cursor.update(metadata, skills=skills, displayName=interface["displayName"])
    yield ".cursor-plugin/plugin.json", cursor

    package = read("package.json")
    package.update(identity)
    package["repository"]["url"] = plugin["repository"] + ".git"
    package["pi"]["skills"] = ["./" + path for path in skills]
    yield "package.json", package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing.")
    args = parser.parse_args()
    drift = False
    for path, expected in projections():
        if read(path) == expected:
            continue
        if args.check:
            print(f"{path} differs from portable metadata or skills/. Run python3 scripts/sync-package.py")
            drift = True
        else:
            (ROOT / path).write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
            print(f"Updated {path}")
    return int(drift)


if __name__ == "__main__":
    raise SystemExit(main())
