"""Offline checks for the repository's deliberately small metadata formats."""

import ast
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
ROUTER = "build-swift-apps"
SOURCE = "https://github.com/Xopoko/build-swift-apps"
SCHEMAS = "https://agent-plugins.org/schemas/1.0.0/"
HOME = re.compile(rb"(?:[a-z]:[\\/]+Users[\\/]+|/(?:Users|home)/)[a-z0-9][\w.-]*", re.I)
LOCAL_REFS = (
    re.compile(r"`((?:(?:\.\.?/)+|references/|shared/|scripts/)[^`\n]*?\.(?:md|py|sh|mjs|json)(?:#[^`\n]*)?)`"),
    re.compile(r"\]\((?![A-Za-z][A-Za-z0-9+.-]*:|#)([^)\n]*?\.(?:md|py|sh|mjs|json)(?:#[^)\n]*)?)\)"),
)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def references(source, text):
    targets = set()
    for pattern in LOCAL_REFS:
        for match in pattern.finditer(text):
            relative = match[1].strip().strip("<>").split("#", 1)[0]
            target = (source.parent / relative).resolve()
            line = text.count("\n", 0, match.start()) + 1
            require(ROOT in target.parents and target.is_file(),
                    f"{source}:{line}: missing or out-of-package reference: {relative}")
            targets.add(target)
    return targets


def check_guides(links, entrypoints):
    """Detect dead guides even if they link to one another."""
    seen = set()
    pending = list(entrypoints)
    while pending:
        page = pending.pop()
        if page in seen:
            continue
        seen.add(page)
        pending.extend(links.get(page, ()))
    orphaned = sorted(str(path.relative_to(ROOT)) for path in links.keys() - seen
                      if path.is_relative_to(ROOT / "shared") or
                      (path.is_relative_to(ROOT / "skills") and "references" in path.relative_to(ROOT).parts))
    require(not orphaned, f"Guides unreachable from any SKILL.md: {orphaned}")


def check_skill(folder):
    skill = folder / "SKILL.md"
    require(skill.is_file(), f"{skill} is missing")
    text = read(skill)
    name = folder.name
    require(len(name) <= 64 and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name),
            f"{skill}: invalid skill name")
    # Keep the two frontmatter scalars portable without a runtime YAML dependency.
    match = re.match(r"---\nname: ([^\n]+)\ndescription: ([^\n]+)\n---\n", text)
    require(match and match[1] == name and text[match.end():].strip(),
            f"{skill}: expected name matching folder, one-line description and body")
    desc = match[2].strip()
    if desc.startswith('"'):
        desc = json.loads(desc)
    else:
        require(re.match(r"[A-Za-z]", desc) and ": " not in desc and " #" not in desc
                and not desc.endswith(":") and desc.lower() not in {"true", "false", "null", "yes", "no", "on", "off"},
                f"{skill}: use a double-quoted description for YAML punctuation")
    require(0 < len(desc.strip()) <= 1024 and not re.search(r"[<>\r\n]", desc),
            f"{skill}: invalid description")

    config = folder / "agents/openai.yaml"
    require(config.is_file(), f"Missing {config}")
    body = read(config)
    expected = "true" if name == ROUTER else "false"
    require(body.count("policy:") == 1 and body.count("allow_implicit_invocation:") == 1 and
            re.search(r"^policy:\n  allow_implicit_invocation: " + expected + "$", body, re.M),
            f"{config}: only the router may be implicit")
    for field in ("short_description", "display_name", "default_prompt"):
        values = re.findall(r"^  " + field + r": (.+)$", body, re.M)
        require(len(values) == 1 and values[0].startswith('"'), f"{config}: check {field}")
        value = json.loads(values[0])
        require(value.strip(), f"{config}: empty {field}")
        if field == "default_prompt":
            require(re.search(r"\$" + re.escape(name) + r"(?![\w-])", value),
                    f"{config}: prompt should invoke ${name}")
        if field == "short_description":
            require(25 <= len(value) <= 64, f"{config}: check short description length")
    return desc


def check_routes(names):
    router = ROOT / "skills" / ROUTER
    body = read(router / "SKILL.md")
    for guide in (router / "references").glob("*.md"):
        require(f"(references/{guide.name})" in body, f"{guide}: route guide is unreachable")
        body += "\n" + read(guide)
    targets = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", body))
    require(targets == names - {ROUTER},
            f"Missing or invalid routes: {sorted(targets ^ (names - {ROUTER}))}")
    readme = read("README.md").split("## Included skills")[-1]
    missing = [name for name in sorted(names) if f"`{name}`" not in readme]
    require(not missing, f"Missing README entries: {missing}")


def check_manifest():
    manifest = json.loads(read("plugin.json"))
    require(manifest["$schema"] == SCHEMAS + "plugin.schema.json" and manifest["name"] == ROUTER
            and manifest["version"].strip(), "Invalid portable plugin identity")
    interface = manifest["extensions"]["com.openai"]["interface"]
    require(manifest["homepage"] == manifest["repository"] == interface["websiteURL"] == SOURCE,
            f"Public plugin URLs must point to {SOURCE}")
    for key in ("composerIcon", "logo"):
        target = (ROOT / interface[key]).resolve()
        require(ROOT in target.parents and target.is_file(), f"Missing or invalid {key}")
    mcp = json.loads(read("mcp.json"))
    require(mcp["$schema"] == SCHEMAS + "mcp.schema.json" and set(mcp["mcpServers"]) == {"mobilebuildmcp"},
            "Expected the local MobileBuildMCP server")
    server = mcp["mcpServers"]["mobilebuildmcp"]
    require(server["type"] == "stdio" and server["command"] == "npx" and
            server["args"] == ["-y", "mobilebuildmcp@2.7.1", "mcp"],
            "Check the tested MobileBuildMCP pin")
    require(set(server["env"]["MOBILEBUILDMCP_ENABLED_WORKFLOWS"].split(",")) ==
            {"simulator", "ui-automation", "debugging"} and
            server["env"]["MOBILEBUILDMCP_SENTRY_DISABLED"] == "true",
            "Check MobileBuildMCP workflow and telemetry settings")
    local = json.loads(read(".agents/plugins/marketplace.json"))
    require(local["name"] == ROUTER and len(local["plugins"]) == 1 and
            local["plugins"][0]["name"] == ROUTER and
            local["plugins"][0]["source"] == {"source": "local", "path": "./"},
            "Codex marketplace must load the plugin from the package root")
    market = json.loads(read(".claude-plugin/marketplace.json"))
    entries = [item for item in market["plugins"] if item.get("name") == ROUTER]
    require(len(entries) == 1 and entries[0]["source"] == "./", "Expected one root Claude plugin")


def main():
    folders = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    require(folders, "No skills found")
    descriptions = [check_skill(folder) for folder in folders]
    require(len(descriptions) == len(set(descriptions)), "Duplicate skill description")
    check_routes({p.name for p in folders})
    check_manifest()
    links = {}
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if {".git", "node_modules"}.intersection(rel.parts) or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        match = HOME.search(data)
        if match:
            line = data.count(b"\n", 0, match.start()) + 1
            raise SystemExit(f"{rel}:{line}: absolute user home path")
        if rel.parts[0] in {"scripts", "skills", "shared", "commands"}:
            if path.suffix == ".md":
                links[path] = references(path, read(path))
            if path.suffix == ".py":
                ast.parse(data, filename=str(rel))
            if path.suffix == ".sh":
                subprocess.run(["bash", "-n", str(path)], check=True)
    check_guides(links, (folder / "SKILL.md" for folder in folders))
    print(f"{len(folders)} skills, {len(folders)-1} routed specialists")


if __name__ == "__main__":
    main()
