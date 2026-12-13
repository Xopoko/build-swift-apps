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
if grep -E '^== (node|asc|axe|ettrace|device-interaction|screenshot-deps) ==$' "$fixture_root/native.out" >/dev/null; then
  echo "Native profiles should not install optional integrations" >&2
  exit 1
fi

run_case all-profiles --all --dry-run
for tool in node asc ettrace; do
  grep -Fx "== $tool ==" "$fixture_root/all-profiles.out" >/dev/null
done
if grep -E '^== (ipsw|gh|axe|apple-skills|device-interaction) ==$' "$fixture_root/all-profiles.out" >/dev/null; then
  echo "Requested a tool without a corresponding workflow" >&2
  exit 1
fi

run_case apple-preview --profile apple-skills --dry-run
grep -Fx "== apple-skills ==" "$fixture_root/apple-preview.out" >/dev/null
run_case explicit-asc --profile asc-capture --dry-run
grep -Fx "== axe ==" "$fixture_root/explicit-asc.out" >/dev/null

# Simulate a local Xcode export. Do not query or change real client settings.
export CODEX_HOME="$fixture_root/Codex Home" PATH="$fixture_root:$PATH"
cat > "$fixture_root/xcrun" <<'STUB'
#!/usr/bin/env bash
set -eu
case "$1" in
  --find) exit 0 ;;
  agent)
    [[ "$2" == skills && "$3" == export ]]
    mkdir -p "$4/device-interaction" "$4/unrelated"
    printf '%s\n' '---' 'description: Fixture' 'name: device-interaction' '---' '# Fixture' > "$4/device-interaction/SKILL.md"
    echo "fixture" > "$4/unrelated/SKILL.md"
    case "${TEST_EXPORT:-ok}" in
      invalid) echo "broken" > "$4/device-interaction/SKILL.md" ;;
      link) ln -s ../unrelated "$4/device-interaction/link" ;;
      failure) exit 1 ;;
    esac
    ;;
  *) exit 1 ;;
esac
STUB
chmod +x "$fixture_root/xcrun"
run_case preview --profile device-interaction --dry-run
[[ ! -e "$CODEX_HOME" ]]
grep -F 'Would export' "$fixture_root/preview.out" >/dev/null
run_case skip-skill --profile device-interaction --skip device-interaction --yes
[[ ! -e "$CODEX_HOME" ]]
for kind in invalid link failure; do
  if TEST_EXPORT="$kind" "$installer" --profile device-interaction --yes >"$fixture_root/$kind.out" 2>&1; then
    echo "Unexpected success for bad export: $kind" >&2
    exit 1
  fi
  [[ ! -e "$CODEX_HOME" ]]
done
run_case skill --profile device-interaction --yes
dest="$CODEX_HOME/skills/device-interaction/SKILL.md"
[[ -s "$dest" && ! -e "$CODEX_HOME/skills/unrelated" ]]
echo "local edit" >> "$dest"
run_case keep-skill --profile device-interaction --yes
grep -Fx 'local edit' "$dest" >/dev/null
echo 'preexisting file' > "$dest"
if "$installer" --profile device-interaction --yes >"$fixture_root/collision.out" 2>&1; then
  exit 1
fi
grep -Fx 'preexisting file' "$dest" >/dev/null

# Exercise installation and discovery against a synthetic future Xcode.
export CODEX_HOME="$fixture_root/All Skills"
cat > "$fixture_root/xcodebuild" <<'STUB'
#!/usr/bin/env bash
echo 'Xcode fixture'
STUB
cat > "$fixture_root/xcrun" <<'STUB'
#!/usr/bin/env bash
set -eu
case "$1" in
  -f|--find) echo "$2" ;;
  agent)
    [[ "$2" == skills && "$3" == export ]]
    for guide in device-interaction app-resizability swiftui-specialist swiftui-whats-new-27 \
      app-intents-specialist app-intents-whats-new-27 xctrace modernize-tests \
      building-document-based-swiftui-applications audit-xcode-security-settings \
      adopt-c-bounds-safety future-guide; do
      mkdir -p "$4/$guide"
      printf '%s\n' '---' "name: $guide" 'description: |' '  Fixture: sample' 'effort: high' '---' 'Body' > "$4/$guide/SKILL.md"
    done
    ;;
  *) exit 1 ;;
esac
STUB
chmod +x "$fixture_root/xcodebuild" "$fixture_root/xcrun"
run_case guides --profile apple-skills --profile device-interaction --yes
[[ ! -e "$CODEX_HOME/skills/future-guide" ]]
doctor="$script_dir/../doctor.sh"
bash "$doctor" --profile device-interaction --profile apple-skills --strict >"$fixture_root/combined"
grep -F 'future-guide' "$fixture_root/combined" >/dev/null
[[ ! -e "$CODEX_HOME/skills/future-guide" ]]
echo "local change" >> "$CODEX_HOME/skills/device-interaction/SKILL.md"
bash "$doctor" --profile apple-skills --strict >"$fixture_root/guides-only"
if bash "$doctor" --profile apple-skills --profile device-interaction --strict >"$fixture_root/changed"; then
  echo "Combined check missed a device skill change" >&2
  exit 1
fi
grep -F 'device-interaction: preserve local copy' "$fixture_root/changed" >/dev/null
grep -Fx 'local change' "$CODEX_HOME/skills/device-interaction/SKILL.md" >/dev/null

echo "install-deps tests passed"
