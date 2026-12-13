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

swift_plugin_has_test_summary() {
  command -v xcrun >/dev/null 2>&1 &&
    xcrun xcresulttool help get test-results summary >/dev/null 2>&1
}

swift_plugin_has_node() {
  command -v node >/dev/null 2>&1 &&
    node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' >/dev/null 2>&1
}

swift_plugin_has_python() {
  command -v python3 >/dev/null 2>&1 &&
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1
}

# Locate the client without starting RocketSim or touching a Simulator.
swift_plugin_rocketsim_cli() {
  local app cli
  if cli="$(command -v rocketsim)" && [[ -f "$cli" && -x "$cli" ]]; then
    printf '%s\n' "$cli"
    return 0
  fi
  for app in /Applications/RocketSim{,\ 2}.app "$HOME"/Applications/RocketSim{,\ 2}.app; do
    cli="$app/Contents/Helpers/rocketsim"
    if [[ -f "$cli" && -x "$cli" ]]; then
      printf '%s\n' "$cli"
      return 0
    fi
  done
  return 1
}
