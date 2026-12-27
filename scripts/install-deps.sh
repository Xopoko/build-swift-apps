#!/usr/bin/env bash
set -euo pipefail

selected_profiles=()
requested_tools=()
skipped_tools=()
dry_run=false
assume_yes=false
no_brew=false
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"

source "$repo_root/scripts/host-requirements.sh"

usage() {
  cat <<'USAGE'
Usage: install-deps.sh [--profile NAME] [--all] [options]

Installs optional host tools used by the Build Swift Apps plugin, or prints
manual setup instructions for tools that cannot be installed safely.

Profiles:
  core         Xcode, SwiftPM, simulator, signing, logging, Python helpers
  remote       Python and OpenSSH client for builds on a configured Mac
  mcp          Optional Apple Xcode MCP bridge
  tuist        Tuist-generated project workflows
  app-store    App Store Connect, packaging, notarization, signing
  screenshots  Simulator capture and Swift screenshot processing
  performance  Instruments, memory graphs and build performance
  simulator    Xcode Simulator
  browser      Node/npm/npx for browser mirrors and package hot reload
  apple-skills  Ten on-demand Xcode guides for Codex (explicit only)
  iphone-settings  Check XcodeGen for iPhone Settings > Developer (explicit only)
  device-interaction  Apple Simulator input skill for Codex (explicit only)
  asc-capture  Existing asc Simulator plans requiring AXe (explicit only)
  ettrace      Instrumented ETTrace capture
  all          All profiles except iphone-settings, apple-skills, device-interaction and asc-capture

Options:
  --profile NAME   Add a profile. Can be repeated.
  --all            Install/check all standard profiles.
  --skip TOOL      Skip a tool. Can be repeated. Examples: node, asc, ettrace.
  --dry-run        Print actions without running installers.
  --yes            Do not prompt before installable actions.
  --no-brew        Do not use Homebrew. Print manual instructions instead.
  --list-profiles  Print profiles and exit.
  -h, --help       Show this help.
USAGE
}

list_profiles() {
  sed -n '/^Profiles:/,/^$/p' "$0" | sed '1d'
}

contains() {
  local needle="$1"
  shift
  local item
  for item in "$@"; do
    [[ "$item" == "$needle" ]] && return 0
  done
  return 1
}

add_profile() {
  local profile="$1"
  if [[ "$profile" == "all" ]]; then
    add_profile core
    add_profile remote
    add_profile mcp
    add_profile tuist
    add_profile app-store
    add_profile screenshots
    add_profile performance
    add_profile simulator
    add_profile browser
    add_profile ettrace
    return
  fi

  case "$profile" in
    core|remote|mcp|tuist|app-store|screenshots|performance|simulator|browser|apple-skills|iphone-settings|device-interaction|asc-capture|ettrace) ;;
    *)
      echo "Unknown profile: $profile" >&2
      usage >&2
      exit 2
      ;;
  esac

  if [[ ${#selected_profiles[@]} -eq 0 ]] || ! contains "$profile" "${selected_profiles[@]}"; then
    selected_profiles+=("$profile")
  fi
}

skip_tool() {
  local tool="$1"
  skipped_tools+=("$tool")
}

is_skipped() {
  local tool="$1"
  [[ ${#skipped_tools[@]} -gt 0 ]] && contains "$tool" "${skipped_tools[@]}"
}

request_tool() {
  local tool="$1"
  if is_skipped "$tool"; then
    return
  fi
  if [[ ${#requested_tools[@]} -eq 0 ]] || ! contains "$tool" "${requested_tools[@]}"; then
    requested_tools+=("$tool")
  fi
}

request_profile_tools() {
  local profile="$1"
  case "$profile" in
    core)
      request_tool xcode
      request_tool git
      request_tool python3
      ;;
    remote)
      request_tool python3
      request_tool ssh
      ;;
    mcp)
      request_tool xcode
      ;;
    browser)
      request_tool xcode
      request_tool node
      ;;
    tuist)
      request_tool tuist
      ;;
    app-store)
      request_tool xcode
      request_tool asc
      ;;
    screenshots)
      request_tool xcode
      ;;
    apple-skills)
      request_tool xcode
      request_tool python3
      request_tool apple-skills
      ;;
    iphone-settings)
      bash "$repo_root/scripts/doctor.sh" --profile iphone-settings
      ;;
    device-interaction)
      request_tool xcode
      request_tool device-interaction
      ;;
    asc-capture)
      request_tool xcode
      request_tool asc
      request_tool axe
      ;;
    performance)
      request_tool xcode
      request_tool python3
      ;;
    ettrace)
      request_tool ettrace
      ;;
    simulator)
      request_tool xcode
      ;;
  esac
}

run_or_print() {
  printf '+ %s\n' "$*"
  if [[ "$dry_run" == false ]]; then
    "$@"
  fi
}

confirm() {
  local prompt="$1"
  if [[ "$assume_yes" == true ]]; then
    return 0
  fi
  if [[ ! -t 0 ]]; then
    echo "Skipping because stdin is not interactive. Re-run with --yes to install: $prompt" >&2
    return 1
  fi
  local answer
  read -r -p "$prompt [y/N] " answer
  case "$answer" in
    y|Y|yes|YES|Yes) return 0 ;;
    *) return 1 ;;
  esac
}

have_brew() {
  command -v brew >/dev/null 2>&1
}

brew_install() {
  local package="$1"
  local reason="$2"

  if [[ "$no_brew" == true ]]; then
    echo "Manual: install $package. Reason: $reason"
    return
  fi

  if [[ "$dry_run" == true ]]; then
    run_or_print brew install "$package"
    return
  fi

  if ! have_brew; then
    echo "Homebrew is not installed. Install $package manually or install Homebrew first: https://brew.sh"
    return
  fi

  if confirm "Install $package with Homebrew for $reason?"; then
    run_or_print brew install "$package"
  else
    echo "Skipped $package"
  fi
}

require_manual() {
  local name="$1"
  local message="$2"
  echo "Manual setup required for $name: $message"
}

install_xcode() {
  local ok=true
  if contains app-store "${selected_profiles[@]}" && ! command -v syspolicy_check >/dev/null 2>&1; then
    echo "Optional syspolicy_check requires macOS 14 or newer."
  fi
  if contains performance "${selected_profiles[@]}"; then
    xcrun --find xctrace >/dev/null 2>&1 || echo "Select full Xcode for Instruments."
    command -v leaks >/dev/null 2>&1 || echo "Memory graph inspection needs the macOS leaks tool."
  fi
  if ! xcrun --find xcodeproj >/dev/null 2>&1; then
    echo "Optional native project editing requires a supporting Xcode. Use the IDE on older versions."
  fi
  if contains core "${selected_profiles[@]}" && ! xcrun --find devicectl >/dev/null 2>&1; then
    echo "Optional physical device diagnostics need devicectl in the selected Xcode."
  fi
  if contains core "${selected_profiles[@]}"; then
    xcrun --find xcstringstool >/dev/null 2>&1 || echo "Optional catalog compilation needs xcstringstool in Xcode."
    command -v lsof >/dev/null 2>&1 || echo "Optional open-file checks need the macOS lsof tool."
  fi
  if ! xcrun --find xcprojformatter >/dev/null 2>&1; then
    echo "Optional JSON formatting requires xcprojformatter in the active Xcode."
  fi
  if contains mcp "${selected_profiles[@]}" && ! xcrun --find mcpbridge >/dev/null 2>&1; then
    echo "Optional Xcode MCP integration needs mcpbridge. Check mcp-server help for session management."
  fi
  if ! swift_plugin_has_test_results; then
    echo "Guarded Xcode selections need xcresulttool test summaries and case results. Select a supporting Xcode."
  fi
  swift_plugin_has_xcode || ok=false
  command -v xcrun >/dev/null 2>&1 || ok=false
  swift_plugin_swift_version swift >/dev/null || ok=false
  swift_plugin_swift_version swiftc >/dev/null || ok=false
  swift_plugin_swift_version xcrun swiftc >/dev/null || ok=false
  command -v sips >/dev/null 2>&1 || ok=false
  command -v iconutil >/dev/null 2>&1 || ok=false

  if [[ "$ok" == true ]]; then
    echo "Xcode tools already available."
    return
  fi

  require_manual xcode "Select full Xcode with simctl. Check swift --version, swiftc --version and xcrun swiftc --version. The sips and iconutil system tools are required for app icon export."
}

install_git() {
  if command -v git >/dev/null 2>&1; then
    echo "git already available."
    return
  fi
  brew_install git "repository cloning, SPM pin checks, and update flows"
}

install_python3() {
  if swift_plugin_has_python; then
    echo "python3 already available."
    return
  fi
  brew_install python "plugin helper scripts (Python 3.9+)"
}

install_node() {
  if swift_plugin_has_node && command -v npm >/dev/null 2>&1 && command -v npx >/dev/null 2>&1; then
    echo "node/npm/npx already available."
    return
  fi
  brew_install node "a current Node.js LTS with npm and npx for the selected profiles"
}

install_tuist() {
  if command -v tuist >/dev/null 2>&1; then
    echo "tuist already available."
    return
  fi

  if [[ "$dry_run" == true ]]; then
    if ! command -v mise >/dev/null 2>&1; then
      run_or_print brew install mise
    fi
    run_or_print mise use -g tuist@latest
    return
  fi

  if ! command -v mise >/dev/null 2>&1; then
    brew_install mise "Tuist version management"
  fi

  if command -v mise >/dev/null 2>&1; then
    if confirm "Install tuist@latest globally through mise?"; then
      run_or_print mise use -g tuist@latest
    else
      echo "Skipped tuist@latest"
    fi
  else
    require_manual tuist "Install mise, then run: mise use -g tuist@latest"
  fi
}

install_asc() {
  if command -v asc >/dev/null 2>&1; then
    echo "asc already available."
    return
  fi
  brew_install asc "App Store Connect CLI workflows. Configure with: asc auth login --key-id ... --issuer-id ... --private-key /path/to/AuthKey.p8"
}

# Export into a private directory. Never point Xcode at a user's skill tree.
install_device_interaction() (
  local dest scratch source
  dest="$(swift_plugin_device_skill_dir)"
  if swift_plugin_has_device_skill "$dest"; then
    echo "device-interaction already installed. Keeping the existing skill."
    return
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    echo "Existing device-interaction path is not a valid skill. Review it manually." >&2
    return 1
  fi
  if [[ "$dry_run" == true ]]; then
    echo "Would export Xcode skills and install only device-interaction in $dest."
    return
  fi
  if ! xcrun --find mcpbridge >/dev/null 2>&1 || ! xcrun --find agent >/dev/null 2>&1; then
    echo "Select Xcode with mcpbridge and agent skills export." >&2
    return 1
  fi
  if ! confirm "Install Apple's device-interaction skill for Codex in $dest?"; then
    echo "Skipped device-interaction"
    return
  fi
  scratch="$(mktemp -d)"
  trap 'rm -rf "$scratch"' EXIT
  xcrun agent skills export "$scratch/export" >/dev/null
  source="$scratch/export/device-interaction"
  if ! swift_plugin_has_device_skill "$source" || [[ -L "$scratch/export" || -n "$(find "$source" -type l -print)" ]]; then
    echo "Xcode did not export a usable device-interaction skill." >&2
    return 1
  fi
  mkdir -p "$(dirname "$dest")"
  mkdir "$dest"
  cp -R "$source/." "$dest/"
  echo "Installed Apple's device-interaction. Refresh Codex and verify Xcode MCP access separately."
)

install_axe() {
  if command -v axe >/dev/null 2>&1; then
    echo "axe already available."
    return
  fi
  brew_install cameroncooke/axe/axe "AXe iOS Simulator accessibility/HID automation used by asc screenshots capture/run"
}

install_ettrace() {
  if command -v ettrace >/dev/null 2>&1; then
    echo "ettrace already available."
    return
  fi
  brew_install emergetools/homebrew-tap/ettrace "iOS simulator ETTrace profiling"
}

install_tool() {
  local tool="$1"
  if is_skipped "$tool"; then
    echo "Skipped $tool"
    return
  fi

  case "$tool" in
    xcode) install_xcode ;;
    git) install_git ;;
    python3) install_python3 ;;
    ssh)
      if command -v ssh >/dev/null 2>&1; then
        echo "SSH client already available."
      else
        require_manual ssh "Install the OpenSSH client on the calling computer."
      fi
      ;;
    node) install_node ;;
    tuist) install_tuist ;;
    asc) install_asc ;;
    apple-skills)
      if [[ "$dry_run" == true ]]; then
        echo "Would compare ten Xcode guides, report new exports and preserve local edits."
      elif confirm "Install or refresh ten Codex guides from the selected Xcode?"; then
        python3 -B "$repo_root/scripts/apple_skills.py" install
      fi
      ;;
    device-interaction) install_device_interaction ;;
    axe) install_axe ;;
    ettrace) install_ettrace ;;
    *)
      echo "Unknown tool: $tool" >&2
      return 2
      ;;
  esac
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      if [[ -z "${2:-}" ]]; then
        echo "--profile requires a value" >&2
        exit 2
      fi
      add_profile "$2"
      shift 2
      ;;
    --all)
      add_profile all
      shift
      ;;
    --skip)
      if [[ -z "${2:-}" ]]; then
        echo "--skip requires a value" >&2
        exit 2
      fi
      skip_tool "$2"
      shift 2
      ;;
    --dry-run)
      dry_run=true
      shift
      ;;
    --yes)
      assume_yes=true
      shift
      ;;
    --no-brew)
      no_brew=true
      shift
      ;;
    --list-profiles)
      list_profiles
      exit 0
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ ${#selected_profiles[@]} -eq 0 ]]; then
  add_profile core
  add_profile mcp
fi

for profile in "${selected_profiles[@]}"; do
  request_profile_tools "$profile"
done

echo "Selected profiles: ${selected_profiles[*]}"
if [[ ${#skipped_tools[@]} -gt 0 ]]; then
  echo "Skipped tools: ${skipped_tools[*]}"
fi

if [[ ${#requested_tools[@]} -gt 0 ]]; then
  for tool in "${requested_tools[@]}"; do
    printf '\n== %s ==\n' "$tool"
    install_tool "$tool"
  done
fi

printf '\nDone. Run ./scripts/doctor.sh'
for profile in "${selected_profiles[@]}"; do
  printf ' --profile %s' "$profile"
done
printf ' to verify.\n'
