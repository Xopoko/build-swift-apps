#!/usr/bin/env bash
# Shared by the read-only doctor and dependency installer.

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

swift_plugin_has_test_summary() {
  command -v xcrun >/dev/null 2>&1 &&
    xcrun xcresulttool help get test-results summary >/dev/null 2>&1
}

swift_plugin_has_node() {
  local profile="$1"
  command -v node >/dev/null 2>&1 &&
    node -e '
      const [major, minor] = process.versions.node.split(".").map(Number);
      const ok = process.argv[1] === "mcp"
        ? (major === 20 && minor >= 19) || (major === 22 && minor >= 12) || major >= 23
        : major > 20 || (major === 20 && minor >= (process.argv[1] === "screenshots" ? 9 : 0));
      process.exit(ok ? 0 : 1);
    ' "$profile" >/dev/null 2>&1
}

swift_plugin_has_python() {
  command -v python3 >/dev/null 2>&1 &&
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1
}
