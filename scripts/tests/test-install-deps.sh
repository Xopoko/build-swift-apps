#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
installer="$script_dir/../install-deps.sh"
fixture_root="$(mktemp -d)"
trap 'rm -rf "$fixture_root"' EXIT

run_case() {
  local name="$1"
  shift
  local output="$fixture_root/$name.out"

  "$installer" "$@" >"$output"
  grep -F "Done. Run ./scripts/doctor.sh" "$output" >/dev/null
}

# Each case exercises an array while it is empty under `set -u`. Apple Bash
# 3.2 treats an unguarded "${array[@]}" expansion as an unbound variable.
run_case first-profile --profile mcp --dry-run
grep -Fx "Selected profiles: mcp" "$fixture_root/first-profile.out" >/dev/null

run_case no-skips --profile browser --dry-run
grep -F "== node ==" "$fixture_root/no-skips.out" >/dev/null

run_case first-request --profile core --dry-run
grep -F "== xcode ==" "$fixture_root/first-request.out" >/dev/null

run_case no-requests --profile browser --skip node --dry-run
grep -Fx "Skipped tools: node" "$fixture_root/no-requests.out" >/dev/null
if grep -F "== node ==" "$fixture_root/no-requests.out" >/dev/null; then
  echo "Skipped node was still requested" >&2
  exit 1
fi

run_case remote --profile remote --dry-run
grep -Fx '== ssh ==' "$fixture_root/remote.out" >/dev/null
grep -Fx '== python3 ==' "$fixture_root/remote.out" >/dev/null
if grep -Fx '== xcode ==' "$fixture_root/remote.out" >/dev/null; then
  echo "The client should not require Xcode" >&2
  exit 1
fi

run_case native --profile core --profile mcp --profile simulator --profile screenshots --profile performance --dry-run
if grep -E '^== (node|asc|axe|ettrace|rocketsim|screenshot-deps) ==$' "$fixture_root/native.out" >/dev/null; then
  echo "Native profiles should not install optional integrations" >&2
  exit 1
fi

run_case all-profiles --all --dry-run
for tool in node asc axe ettrace; do
  grep -Fx "== $tool ==" "$fixture_root/all-profiles.out" >/dev/null
done
if grep -E '^== (ipsw|gh) ==$' "$fixture_root/all-profiles.out" >/dev/null; then
  echo "Requested a tool without a corresponding workflow" >&2
  exit 1
fi

echo "install-deps tests passed"
