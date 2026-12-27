#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/host-requirements.sh"

missing_required=0
missing_optional=0
selected_profiles=()
strict=false
seen_checks="|"

usage() {
  cat <<'USAGE'
Usage: doctor.sh [--profile NAME] [--all] [--strict]

Checks host tools used by the Build Swift Apps plugin.

Profiles:
  core         Xcode, SwiftPM, simulator, signing, logging, Python helpers
  remote       Python and OpenSSH client for builds on a configured Mac
  mcp          Optional Apple Xcode MCP bridge
  tuist        Tuist-generated project workflows
  app-store    App Store Connect, packaging, notarization, signing
  screenshots  Simulator capture and Swift screenshot processing
  performance  Instruments, memory graphs and build performance
  simulator    Simulator and optional Apple device input
  browser      Node/npm/npx for browser mirrors and package hot reload
  apple-skills  Ten on-demand Xcode guides for Codex (explicit only)
  iphone-settings  Check XcodeGen for iPhone Settings > Developer (explicit only)
  device-interaction  Apple Simulator input skill for Codex (explicit only)
  asc-capture  Existing asc Simulator plans requiring AXe (explicit only)
  ettrace      Instrumented ETTrace capture
  all          All profiles except iphone-settings, apple-skills, device-interaction and asc-capture

Options:
  --profile NAME   Add a profile to check. Can be repeated.
  --all            Check all standard profiles.
  --strict         Exit non-zero when required tools are missing.
  -h, --help       Show this help.
USAGE
}

contains_profile() {
  local needle="$1"
  local item
  if [[ ${#selected_profiles[@]} -eq 0 ]]; then
    return 1
  fi
  for item in "${selected_profiles[@]}"; do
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

  if ! contains_profile "$profile"; then
    selected_profiles+=("$profile")
  fi
}

already_checked() {
  local key="$1"
  case "$seen_checks" in
    *"|$key|"*) return 0 ;;
  esac
  seen_checks="${seen_checks}${key}|"
  return 1
}

result_ok() {
  printf '  [ok]      %-18s %s\n' "$1" "$2"
}

result_missing() {
  local level="$1"
  local name="$2"
  local hint="$3"
  printf '  [missing] %-18s %s\n' "$name" "$hint"
  if [[ "$level" == "required" ]]; then
    missing_required=$((missing_required + 1))
  else
    missing_optional=$((missing_optional + 1))
  fi
}

check_command() {
  local name="$1"
  local level="$2"
  local hint="$3"

  already_checked "cmd:$name" && return

  if command -v "$name" >/dev/null 2>&1; then
    result_ok "$name" "$(command -v "$name")"
  else
    result_missing "$level" "$name" "$hint"
  fi
}

check_executable() {
  local name="$1"
  local path="$2"
  local level="$3"
  local hint="$4"

  already_checked "exe:$path" && return

  if [[ -x "$path" ]]; then
    result_ok "$name" "$path"
  elif command -v "$name" >/dev/null 2>&1; then
    result_ok "$name" "$(command -v "$name")"
  else
    result_missing "$level" "$name" "$hint"
  fi
}

check_xcode_select() {
  already_checked "xcode-select" && return

  if command -v xcode-select >/dev/null 2>&1 && xcode-select -p >/dev/null 2>&1; then
    result_ok "xcode-select" "$(xcode-select -p)"
  else
    result_missing required "xcode-select" "Install Xcode or run: xcode-select --install"
  fi
}

check_xcrun_tool() {
  local tool="$1"
  local level="$2"
  local hint="$3"

  already_checked "xcrun-tool:$tool" && return

  if command -v xcrun >/dev/null 2>&1 && xcrun -f "$tool" >/dev/null 2>&1; then
    result_ok "$tool" "$(xcrun -f "$tool")"
  else
    result_missing "$level" "$tool" "$hint"
  fi
}

check_xcode_runtime() {
  already_checked "xcode-runtime" && return
  if swift_plugin_has_xcode; then
    result_ok "Xcode" "$(xcodebuild -version | head -n 1) with simctl"
  else
    result_missing required "Xcode" "Select full Xcode and verify xcodebuild -version and xcrun --find simctl."
  fi
}

check_swift_compilers() {
  local driver="" compiler="" xcode=""
  if driver="$(swift_plugin_swift_version swift)"; then
    result_ok swift "$driver on PATH"
  else
    result_missing required swift "Verify swift --version and the active toolchain."
  fi
  if compiler="$(swift_plugin_swift_version swiftc)"; then
    result_ok swiftc "$compiler on PATH"
  else
    result_missing required swiftc "Verify swiftc --version on the build host."
  fi
  if xcode="$(swift_plugin_swift_version xcrun swiftc)"; then
    result_ok "xcrun swiftc" "$xcode"
  else
    result_missing required "xcrun swiftc" "Check DEVELOPER_DIR and TOOLCHAINS."
  fi
  if [[ -n "$driver" && -n "$compiler" && -n "$xcode" &&
        ( "$driver" != "$compiler" || "$compiler" != "$xcode" ) ]]; then
    echo "  [note] Swift versions differ. Verify the compiler used by the target."
  fi
}

check_node_runtime() {
  local profile="$1"
  if swift_plugin_has_node; then
    if ! already_checked "cmd:node"; then
      result_ok "node" "$(node --version) at $(command -v node)"
    fi
  else
    result_missing required "node" "Use a current Node.js LTS for $profile. See docs/INSTALL.md."
  fi
}

check_python_runtime() {
  already_checked "cmd:python3" && return
  if swift_plugin_has_python; then
    result_ok "python3" "$(python3 --version) at $(command -v python3)"
  else
    result_missing required "python3" "Install Python 3.9 or later."
  fi
}

check_device_input() {
  local level=optional dir
  already_checked "device-interaction" && return
  if contains_profile device-interaction; then
    level=required
  fi
  check_xcrun_tool mcpbridge "$level" "Select Xcode with the MCP bridge for device input."
  dir="$(swift_plugin_device_skill_dir)"
  if swift_plugin_has_device_skill "$dir"; then
    result_ok device-interaction "Codex skill file found. Check client tools and delegation before use."
  else
    result_missing "$level" device-interaction "For Codex use ./scripts/install-deps.sh --profile device-interaction. Other clients can supply their own skill."
  fi
}

check_apple_skills() {
  local args=(check)
  if contains_profile device-interaction; then
    args+=(--include-device)
  fi
  check_xcode_runtime
  if swift_plugin_has_python && python3 -B "$(dirname "${BASH_SOURCE[0]}")/apple_skills.py" "${args[@]}"; then
    result_ok apple-skills "Selected local skills match the Xcode export."
  else
    result_missing required apple-skills "Check Python 3.9+, Xcode export and local changes. See docs/INSTALL.md."
  fi
}

check_profile() {
  local profile="$1"
  printf '\n== %s ==\n' "$profile"

  case "$profile" in
    core)
      check_xcode_select
      check_xcode_runtime
      check_command xcrun required "Install Xcode or Command Line Tools."
      check_swift_compilers
      check_xcrun_tool xcodeproj optional "Use Xcode with the project CLI or edit in the IDE."
      if ! contains_profile iphone-settings; then
        check_xcrun_tool devicectl optional "Physical device inspection needs a supporting Xcode."
      fi
      check_xcrun_tool xcstringstool optional "Use a supporting Xcode for catalog compilation."
      check_command lsof optional "Open-file checks for concurrent builds need lsof."
      if [[ -n "${DEVELOPER_DIR:-}" ]]; then
        printf '  DEVELOPER_DIR is set. Compare the effective Xcode with the system selection using shared/swift_toolchain.py --environment.\n'
      fi
      check_xcrun_tool xcprojformatter optional "Use a supporting Xcode for JSON formatting."
      if swift_plugin_has_test_results; then
        result_ok "xcresulttool" "Test summaries and case results available"
      else
        result_missing optional "xcresulttool" "Select Xcode with test summaries and case results for guarded Xcode tests."
      fi
      check_command git required "Install Xcode Command Line Tools or Homebrew git."
      check_python_runtime
      check_command lldb optional "Install Xcode for debugger workflows."
      check_executable log /usr/bin/log optional "macOS unified logging tool should exist at /usr/bin/log."
      check_executable codesign /usr/bin/codesign optional "Install Xcode or Command Line Tools."
      check_executable security /usr/bin/security optional "macOS keychain tool should exist at /usr/bin/security."
      check_executable plutil /usr/bin/plutil optional "macOS plist tool should exist at /usr/bin/plutil."
      check_executable sips /usr/bin/sips required "macOS image utility should exist at /usr/bin/sips."
      check_executable iconutil /usr/bin/iconutil required "macOS icon utility should exist at /usr/bin/iconutil."
      check_executable spctl /usr/sbin/spctl optional "macOS Gatekeeper tool should exist at /usr/sbin/spctl."
      ;;
    remote)
      check_python_runtime
      check_command ssh required "Install the OpenSSH client on the calling computer."
      ;;
    mcp)
      if contains_profile device-interaction; then
        check_device_input
      else
        check_xcrun_tool mcpbridge optional "Use a supporting Xcode for agent tools. CLI builds work without MCP."
      fi
      check_xcrun_tool mcp-server optional "Only needed for managing Xcode MCP sessions."
      ;;
    browser)
      if [[ "$(uname -m)" != arm64 ]]; then
        result_missing required "serve-sim" "Browser mirroring needs an Apple silicon Mac."
      fi
      check_xcode_runtime
      check_node_runtime "$profile"
      check_command npm required "Install Node.js, for example: brew install node."
      check_command npx required "Install Node.js, for example: brew install node."
      ;;
    tuist)
      check_command mise optional "Install mise: brew install mise."
      check_command tuist optional "Install with mise: mise use -g tuist@latest."
      ;;
    app-store)
      check_command asc optional "Install App Store Connect CLI: brew install asc. Configure with: asc auth login --key-id ... --issuer-id ... --private-key /path/to/AuthKey.p8"
      check_command syspolicy_check optional "Use on macOS 14+ for app distribution checks."
      check_xcrun_tool notarytool optional "Install full Xcode for notarization workflows."
      check_xcrun_tool stapler optional "Install full Xcode for notarization workflows."
      check_executable codesign /usr/bin/codesign optional "Install Xcode or Command Line Tools."
      check_executable security /usr/bin/security optional "macOS keychain tool should exist at /usr/bin/security."
      check_executable plutil /usr/bin/plutil optional "macOS plist tool should exist at /usr/bin/plutil."
      check_executable spctl /usr/sbin/spctl optional "macOS Gatekeeper tool should exist at /usr/sbin/spctl."
      ;;
    screenshots)
      check_xcode_runtime
      check_xcrun_tool swift required "Select Xcode with the Swift interpreter."
      check_command sips required "Use macOS for screenshot validation."
      check_command kou optional "Install Koubou only for framing."
      ;;
    asc-capture)
      check_xcode_runtime
      check_command asc required "Install App Store Connect CLI for asc plans."
      check_command axe required "Install AXe for asc plans."
      ;;
    ettrace)
      check_command ettrace required "Install ETTrace for instrumented captures."
      ;;
    performance)
      check_xcrun_tool xctrace optional "Select full Xcode for Instruments."
      check_command leaks optional "Use the macOS leaks tool for memory graphs."
      check_python_runtime
      check_xcode_runtime
      check_command xcrun required "Install Xcode or Command Line Tools."
      check_command dwarfdump optional "Install Xcode or Command Line Tools."
      ;;
    apple-skills) check_apple_skills ;;
    iphone-settings)
      check_xcode_runtime
      check_python_runtime
      check_xcrun_tool devicectl required "Select Xcode with physical device support."
      check_command xcodegen required "Provide XcodeGen on PATH for the temporary XCUITest runner."
      ;;
    simulator|device-interaction)
      check_xcode_runtime
      check_device_input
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
    --strict)
      strict=true
      shift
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
fi

echo "Build Swift Apps environment check"
for profile in "${selected_profiles[@]}"; do
  check_profile "$profile"
done

printf '\nSummary: %d required missing, %d optional missing\n' "$missing_required" "$missing_optional"

if [[ "$strict" == true && "$missing_required" -gt 0 ]]; then
  exit 1
fi

exit 0
