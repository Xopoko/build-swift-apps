# Installation

The skills work from a checkout. Only install dependencies for the workflows
you use. Source review and local Swift code changes need no MCP server.

## Execution Host

Xcode, Apple Simulator, Apple-target SwiftPM builds, Tuist, signing,
notarization, and other Apple-toolchain commands must run on macOS. If the
agent UI runs on Windows or Linux, open the Apple project as a Mac SSH project
or use an already configured remote MobileBuildMCP or legacy XcodeBuildMCP connection.
Use the paths, toolchain and simulator IDs on that Mac. The
bundled MCP definition is the local-Mac default and should not replace a
host-specific remote transport.

For a separate checkout on each host, [Remote Mac Runner](../skills/remote-mac-runner/SKILL.md)
can compare selected files and start a build over one existing SSH connection.
The client needs Python 3.9+ and [OpenSSH](https://man.openbsd.org/ssh_config.5) with a configured host alias and
verified host key. On Windows check `py -3 --version` and `ssh -V` in
PowerShell. With Bash use `./scripts/doctor.sh --profile remote --strict`.
These checks stay local. The Mac needs `python3` 3.9+ in the noninteractive
session and the project's tools. Only the client needs the plugin. The helper
stages three bundled Python files in a private temporary directory on the Mac
and removes them on normal exit. Project files must already be there.

Source-only review, deterministic offline helpers, and network/API workflows
may run on another host when their own dependencies support it. The repository
installer, doctor and dependency installer use Bash. Run their Apple
development profiles on the Mac. On another host, use its native plugin install
flow and enable only supported workflows rather than treating a missing Apple
binary as an install failure to repair locally.

## Quick Install

With a current Codex CLI, use a clean checkout or an extracted release.
A local marketplace copies the plugin into the agent cache. Keep unrelated
files, private notes and credentials outside the package root.

```bash
# From the directory containing plugin.json and .agents/plugins/marketplace.json
codex plugin marketplace add "$PWD"
codex plugin add build-swift-apps@build-swift-apps --json
./scripts/doctor.sh --profile core --profile mcp --strict
```

Open a new chat. Use one marketplace for this plugin. The portable
[Agent Plugins layout](https://developers.openai.com/plugins/build/plugins)
includes `plugin.json`, `mcp.json` and `skills/`. Compatibility clients can
use `.codex-plugin/plugin.json` and `.mcp.json` from the same directory.

## Personal Codex marketplace

For the existing `build-swift-apps@local` installation flow or guided
dependency setup, use the local installer. It needs `git` and `python3`. On a fresh Mac, install
Xcode Command Line Tools first if either command is missing:

```bash
xcode-select --install
```

```bash
mkdir -p "$HOME/.agents/plugins/plugins"
git clone https://github.com/Xopoko/build-swift-apps.git \
  "$HOME/.agents/plugins/plugins/build-swift-apps"
cd "$HOME/.agents/plugins/plugins/build-swift-apps"

./scripts/install-local-plugin.sh
./scripts/doctor.sh --profile core --profile mcp
```

The personal installer keeps the name of an existing marketplace and any
custom plugin policy. For a new marketplace it performs these steps.

- clones or updates the plugin at `~/.agents/plugins/plugins/build-swift-apps`
- writes or updates `~/.agents/plugins/marketplace.json`
- registers the marketplace and installs `build-swift-apps@local` with the
  Codex CLI. Older CLI versions can enable it through `~/.codex/config.toml`
- offers to install the default dependency profiles: `core` and `mcp`

Start a new Codex thread after installing or reinstalling the plugin so new
skills and MCP servers are loaded.

## Install From A Custom Location

Use `--plugin-dir` for another checkout under your home directory. For a
separate marketplace, put the checkout under the marketplace root and use
`.agents/plugins/marketplace.json` inside that root.

```bash
marketplace_root="$PWD/team-marketplace"
./scripts/install-local-plugin.sh \
  --plugin-dir "$marketplace_root/plugins/build-swift-apps" \
  --marketplace-file "$marketplace_root/.agents/plugins/marketplace.json" \
  --marketplace-name team-swift
```

Use `--skip-codex` to skip registration and installation in Codex.

## Install For Other Agents

### Claude Code

This repository ships Claude Code plugin metadata in `.claude-plugin/`. The
marketplace manifest points at this repository root, while skills, commands,
MCP config, and support files stay at the plugin root.

```text
/plugin marketplace add Xopoko/build-swift-apps
/plugin install build-swift-apps@build-swift-apps
/reload-plugins
```

Or from a terminal:

```bash
claude plugin marketplace add Xopoko/build-swift-apps
claude plugin install build-swift-apps@build-swift-apps
```

Claude stores enabled plugin versions in its own runtime cache. If you plan to
use `appstore-screenshot-studio`, run the dependency installer from the cloned marketplace checkout
after installing or updating the plugin; it will also update detected Claude and
Codex cache copies:

```bash
cd "$HOME/.claude/plugins/marketplaces/build-swift-apps"
./scripts/install-deps.sh --profile screenshots --yes
```

For local development, run Claude Code from a trusted checkout and use its
local plugin testing flow:

```bash
claude --plugin-dir .
```

Claude Code namespaces plugin skills. For example:

```text
/build-swift-apps:ios-simulator-debugger
/build-swift-apps:xcode-build-strategist
```

### Cursor

This repository ships Cursor plugin metadata in `.cursor-plugin/plugin.json`.
The manifest lists every skill under `skills/`, so the same package can be
submitted to or tested with Cursor's plugin system.

Until a marketplace listing is live, use Cursor's local plugin testing flow for
a checkout that contains `.cursor-plugin/plugin.json`, or copy the desired skill
directories into the skill location supported by your Cursor version.

### pi

The root `package.json` includes a `pi.skills` list for tools that install
Agent Skills through `pi`:

```bash
pi install https://github.com/Xopoko/build-swift-apps
```

### Manual Skill Install

For plain Agent Skills, keep the checkout intact and point the agent at its
`skills/` directory if it supports a custom location. For an agent that reads
skills from a fixed directory and follows symlinks, link the skills you need:

```bash
mkdir -p "$AGENT_SKILLS_DIR"
ln -s "$PWD/skills/macos-signing-inspector" "$AGENT_SKILLS_DIR/"
```

You can copy an individual skill if it only uses files in its own directory.
Skills that link to siblings or `shared/` need the original layout. Manual
installation provides the skill files. Configure any MCP server they require in
your agent separately.

## Dependency Profiles

Use `doctor.sh` to inspect the current machine without installing anything:

```bash
./scripts/doctor.sh --all
./scripts/doctor.sh --profile core --profile tuist --strict
```

Use `install-deps.sh` to install or receive manual setup instructions:

```bash
./scripts/install-deps.sh --profile core --profile mcp
./scripts/install-deps.sh --profile tuist --profile performance --dry-run
./scripts/install-deps.sh --all --skip ettrace
```

Profiles:

| Profile | Covers | Install behavior |
| --- | --- | --- |
| `remote` | Client for remote builds | Checks Python 3.9+ and the SSH client. Python can use Homebrew. Configure OpenSSH separately. |
| `core` | Xcode, SwiftPM, simulator, signing, logging, Python 3.9+ helpers, and macOS icon export tools (`sips`, `iconutil`) | Installs `python3` and `git` with Homebrew when missing. Xcode and macOS system tools are manual. |
| `mcp` | Node.js, npm and npx for MobileBuildMCP | Installs Node.js, including `node`, `npm`, and `npx`, with Homebrew when missing. |
| `tuist` | Tuist migration, generated projects, flaky-test/debugging workflows | Installs `mise` with Homebrew when missing, then installs `tuist@latest` through `mise`. |
| `app-store` | App Store Connect, notarization, packaging, signing | Installs/checks the public `asc` CLI and checks Xcode notarization tools. |
| `screenshots` | App Store screenshot capture and generation scripts | Installs/checks AXe (`axe`) for `asc screenshots capture/run`, Node.js, and bundled `appstore-screenshot-studio` script dependencies with `npm install --prefix skills/appstore-screenshot-studio/scripts`. |
| `performance` | Instruments, memory graphs, ETTrace and build performance | Installs `ettrace` with Homebrew when missing. Xcode tools remain manual. |
| `simulator` | RocketSim simulator interaction workflows and `serve-sim` browser mirroring | Checks for the RocketSim CLI, Xcode simulator tools and Node/npx. Install RocketSim manually when needed. |
| `all` | Every profile above | Combines all checks and install prompts. |

## Skip Or Select Tools

Every installable tool is optional. You can skip individual tools:

```bash
./scripts/install-deps.sh --all --skip asc --skip axe --skip screenshot-deps --skip ettrace
```

You can also run the plugin with partial dependencies. Skills that require a
missing tool should fail early with a clear preflight error. For example, you
can use SwiftUI refactor skills without `asc`, `axe`, `screenshot-deps`, `ettrace`, or
`RocketSim`.

## Manual Setup Notes

### Xcode And Command Line Tools

Install Xcode from the Mac App Store or Apple Developer downloads. Check
the selected toolchain. With multiple installations, set `DEVELOPER_DIR`
for this shell to the required Xcode path.

```bash
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
xcodebuild -version
xcrun simctl list devices available
```

If only the command line tools are needed for a machine, run:

```bash
xcode-select --install
```

Accept the Xcode license if Xcode prompts for it before builds can run.

### Swift 6 and later

The core doctor checks `swift --version`, `swiftc --version` and
`xcrun swiftc --version`. A standalone [Swift.org release](https://www.swift.org/install/macos/)
can coexist with the Apple compiler. The installer leaves toolchain selection
to the project. Compare them on the actual build host with
`python3 shared/swift_toolchain.py` from the plugin root. See
[per-target inspection](../shared/swift-toolchain.md) for SwiftPM and Xcode.

Use the compiler the project requires. The migration guide covers Swift
6.0 through 6.4.3 and mixed Swift 5/6 projects. The plugin does not
require every target to use the newest compiler. Preserve any project
pins, including the CI image and Xcode version. To select a different
installed Xcode for a single command, set `DEVELOPER_DIR` on that command.
Check the Swift compiler in the build log, especially for custom toolchains.

The [guarded test helper](../shared/test-plans.md) runs on the build host
using Python 3.9+ and the active SwiftPM or Xcode. Its Xcode path also needs
`xcrun xcresulttool help get test-results summary` to succeed. The core
doctor checks this optional capability. For older Xcode use the project's
test command and inspect its result bundle directly.

The helper works offline with local dependencies. Maintainers can optionally
[compare traces with HarnessMM](../CONTRIBUTING.md#check-test-transitions)
using Node.js from the MCP profile and a trusted source checkout.

### MCP Servers

The only bundled server is local
[MobileBuildMCP 2.7.1](https://github.com/getsentry/MobileBuildMCP/releases/tag/v2.7.1).
It runs with `npx` and enables simulator, UI automation and debugging workflows.
The first run downloads npm dependencies. Use a current Node.js LTS. The
resolved CLI dependencies require Node 20.19+ on 20.x, 22.12+ on 22.x,
or 23+. Screenshot Studio needs Node 20.9+, and serve-sim needs Node 20+.

After upgrading, check any server-name filters or custom transports that
refer to `xcodebuildmcp`. The new package uses `mobilebuildmcp` and
`MOBILEBUILDMCP_*` environment variables. Avoid starting two servers for
the same work. The native fallback uses `xcodebuild` and `xcrun simctl`.

The hosted `apple-docs` server and the disabled Xcode bridge entry moved
out of the bundled configuration. Use the SDK and Apple documentation
directly, or configure a provider in the host if needed. The previous
optional HTTP endpoint was `https://sosumi.ai/mcp`. It receives queries.
For Xcode's own bridge, verify `xcrun --find mcpbridge` first and configure
`xcrun mcpbridge` separately. Keep project-specific connections in the host.

To expose only the skills without server startup, follow the
[manual install](#manual-skill-install) and leave MCP unconfigured.

### Tuist

Use the repository-pinned Tuist version or wrapper when present. For a new
machine without a project pin, the optional installer offers a global version
through `mise`.

```bash
brew install mise
mise use -g tuist@latest
tuist version
```

Project-specific Tuist auth, registry, and cache configuration still belongs to
the project using Tuist.

### App Store Connect

The App Store Connect skills use the public `asc` CLI from
`rorkai/App-Store-Connect-CLI`.

Install it through the dependency installer or directly:

```bash
./scripts/install-deps.sh --profile app-store
# or:
brew install asc
asc version
```

Configure it with an App Store Connect API key:

```bash
asc auth login \
  --name "MyApp" \
  --key-id "ABC123DEFG" \
  --issuer-id "00000000-0000-0000-0000-000000000000" \
  --private-key "$HOME/AuthKey_<KEY_ID>.p8" \
  --network
```

For headless or CI machines, `--bypass-keychain` stores configuration on
disk. Point `ASC_CONFIG_PATH` at a protected location outside the repository.
The examples use a team key and `--network` requests credential validation.

```bash
asc auth login \
  --bypass-keychain \
  --name "CI" \
  --key-id "$ASC_KEY_ID" \
  --issuer-id "$ASC_ISSUER_ID" \
  --private-key "$ASC_PRIVATE_KEY_PATH" \
  --network
```

Xcode provides `xcrun notarytool` and `xcrun stapler`. On macOS 14+,
`syspolicy_check distribution` assesses exported apps. Other local checks
use `codesign`, `spctl`, `security` and `plutil`.

### Store Screenshot Generation

Optional framing uses Koubou (`kou`). Check `asc screenshots frame --help` for
its compatible release and device frame setup.

Local capture through `asc screenshots capture` and `asc screenshots run` uses
the AXe simulator automation binary (`axe`) for iOS Simulator accessibility and
HID control. The `appstore-screenshot-studio` skill also bundles Node scripts
under `skills/appstore-screenshot-studio/scripts` for workspace scaffolding,
public App Store metadata lookup, and panel cropping. Install both through the
profile:

```bash
./scripts/install-deps.sh --profile screenshots
axe --version
```

Manual install:

```bash
brew install cameroncooke/axe/axe
npm install --prefix skills/appstore-screenshot-studio/scripts
```

Image generation is intentionally left to the active agent environment or the
project's own design pipeline. Capture uses `axe`; cropping and workspace setup
use local Node dependencies.

When runtime cache copies already exist, `install-deps.sh --profile screenshots`
also installs `sharp` into detected Codex and Claude plugin cache directories so
`<skill-dir>/scripts/*.mjs` works from the agent's actual skill path.

### Profiling

Use Xcode Instruments (`xcrun xctrace`) for sampling and the macOS
`leaks` tool for memory graphs. For ETTrace workflows, install the host
runner with Homebrew.

```bash
brew install emergetools/homebrew-tap/ettrace
```

ETTrace capture in Simulator also requires temporarily linking a matching
`ETTrace.xcframework` into the app target, as described in the
`ios-ettrace-profiler` skill.

### RocketSim

In RocketSim, open Settings > CLI & Agent to install the
[RocketSim CLI](https://www.rocketsim.app/docs/features/agentic-development/rocketsim-cli/).
The doctor and installer check PATH first, then common app bundles.
A binary on disk does not prove a running connection. Use `rocketsim doctor`
to diagnose the app connection or Simulator permissions.

### Simulator Browser

The iOS Simulator browser skill uses `npx --yes serve-sim@0.1.50` with a
specific simulator UDID on an Apple silicon Mac. The mirror binds to loopback
by default. Check [Device Hub and keyboard prerequisites](https://github.com/EvanBacon/serve-sim)
for Xcode 27. SwiftUI package previews also use
the bundled Node launcher at
`skills/ios-simulator-browser/scripts/swiftui-preview-browser.mjs`, which
generates a disposable Xcode host project outside the user's source tree.

## Updating

For the bundled marketplace, update your checkout or replace the extracted
release directory, then run `codex plugin add build-swift-apps@build-swift-apps --json`.
If the folder moved, register the new root first. Start a new chat.

For an existing personal `build-swift-apps@local` checkout:

```bash
git pull --ff-only
./scripts/install-local-plugin.sh --skip-deps
```

For a custom checkout or marketplace, pass the same paths and marketplace name
you used to install it. Start a new Codex chat after reinstalling.

For Claude Code:

```bash
claude plugin marketplace update build-swift-apps
claude plugin update build-swift-apps@build-swift-apps
cd "$HOME/.claude/plugins/marketplaces/build-swift-apps"
./scripts/install-deps.sh --profile screenshots --yes
```
