#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$repo_root"

echo "Checking shell scripts, manifests, and skill paths"
python3 -B scripts/validate_package.py
python3 -B scripts/sync-package.py --check
echo "Package validation passed"
