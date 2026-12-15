#!/usr/bin/env bash
# Host checks for the read-only doctor and dependency installer.

swift_plugin_has_xcode() {
  command -v xcodebuild >/dev/null 2>&1 &&
    xcodebuild -version >/dev/null 2>&1 &&
    xcrun --find simctl >/dev/null 2>&1
}

swift_plugin_swift_version() {
  local output
  output="$("$@" --version 2>&1)" || return 1
  # Some releases print a separate swift-driver version first.
  if [[ "$output" =~ Swift[[:space:]]version[[:space:]]([0-9]+\.[0-9]+(\.[0-9]+)?) ]]; then
    printf '%s\n' "${BASH_REMATCH[1]}"
  else
    return 1
  fi
}

swift_plugin_has_test_results() {
  command -v xcrun >/dev/null 2>&1 &&
    xcrun xcresulttool help get test-results summary >/dev/null 2>&1 &&
    xcrun xcresulttool help get test-results tests >/dev/null 2>&1
}

swift_plugin_has_node() {
  command -v node >/dev/null 2>&1 &&
    node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' >/dev/null 2>&1
}

swift_plugin_has_python() {
  command -v python3 >/dev/null 2>&1 &&
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1
}

# A file on disk does not prove that the client loaded it or granted access.
swift_plugin_device_skill_dir() {
  printf '%s/skills/device-interaction\n' "${CODEX_HOME:-$HOME/.codex}"
}

swift_plugin_has_device_skill() {
  local file="$1/SKILL.md"
  [[ -f "$file" && -r "$file" ]] &&
    awk 'NR == 1 { if ($0 != "---") exit }
         closed { if (NF) { body = 1; exit }; next }
         NR > 1 && $0 == "---" { closed = 1; next }
         /^name: *(device-interaction|"device-interaction") *$/ { found = 1 }
         /^description: *[^ ]/ { description = 1 }
         END { exit !(found && description && body) }' "$file"
}
