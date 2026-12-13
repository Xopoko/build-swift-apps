#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
doctor="$script_dir/../doctor.sh"

single_output="$(bash "$doctor" --profile tuist)"
grep -Fx "== tuist ==" <<<"$single_output" >/dev/null
grep -F "Summary:" <<<"$single_output" >/dev/null

duplicate_output="$(bash "$doctor" --profile tuist --profile tuist)"
[[ "$(grep -Fc "== tuist ==" <<<"$duplicate_output")" -eq 1 ]]

if bash "$doctor" --profile unknown >/dev/null 2>&1; then
  echo "unknown profile unexpectedly succeeded" >&2
  exit 1
else
  status=$?
  [[ "$status" -eq 2 ]]
fi

# Executable shims alone are insufficient when full Xcode is unselected
# or Node is incompatible with the optional browser launcher.
fixture_root="$(mktemp -d)"
trap 'rm -rf "$fixture_root"' EXIT
for tool in node xcodebuild; do
  printf '%s\n' '#!/usr/bin/env bash' 'exit 1' > "$fixture_root/$tool"
  chmod +x "$fixture_root/$tool"
done
if PATH="$fixture_root:$PATH" bash "$doctor" --profile core --profile mcp --strict >"$fixture_root/out"; then
  echo "Broken tools unexpectedly passed strict checks" >&2
  exit 1
fi
grep -F '[missing] Xcode ' "$fixture_root/out" >/dev/null
if grep -F '[missing] node ' "$fixture_root/out" >/dev/null; then
  echo "Native builds unexpectedly require Node" >&2
  exit 1
fi
PATH="$fixture_root:$PATH" bash "$doctor" --profile browser >"$fixture_root/out"
grep -F '[missing] node ' "$fixture_root/out" >/dev/null

# The remote client check must neither connect nor depend on Xcode.
printf '%s\n' '#!/usr/bin/env bash' "touch '$fixture_root/attempt'" > "$fixture_root/ssh"
chmod +x "$fixture_root/ssh"
PATH="$fixture_root:$PATH" bash "$doctor" --profile remote --strict >"$fixture_root/remote"
grep -F "$fixture_root/ssh" "$fixture_root/remote" >/dev/null
[[ ! -e "$fixture_root/attempt" ]]

# Simulate a standalone Swift release alongside a different Xcode compiler.
for tool in swift swiftc xcrun; do
  cat >"$fixture_root/$tool" <<'SH'
#!/usr/bin/env bash
case "$1" in
  --version) echo "swift-driver version: 1.2 Apple Swift version 6.4.3 (swift-6.4.3-RELEASE)" >&2 ;;
  swiftc) echo "Apple Swift version 6.4.2 (swiftlang-6.4.2)" ;;
  *) exit 1 ;;
esac
SH
  chmod +x "$fixture_root/$tool"
done
PATH="$fixture_root:$PATH" bash "$doctor" --profile core >"$fixture_root/versions"
grep -F '6.4.3 on PATH' "$fixture_root/versions" >/dev/null
grep -F 'Swift versions differ' "$fixture_root/versions" >/dev/null

# PATH installations work even without the optional bundled agent skill.
printf '%s\n' '#!/usr/bin/env bash' 'exit 1' > "$fixture_root/rocketsim"
chmod +x "$fixture_root/rocketsim"
PATH="$fixture_root:$PATH" bash "$doctor" --profile simulator >"$fixture_root/simulator"
grep -F "$fixture_root/rocketsim" "$fixture_root/simulator" >/dev/null

echo "doctor tests passed"
