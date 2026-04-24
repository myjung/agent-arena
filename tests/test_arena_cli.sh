#!/usr/bin/env bash
# Smoke tests for the arena CLI — no docker, no credentials required.
set -euo pipefail
cd "$(dirname "$0")/.."

PASS=0; FAIL=0

check() {
  local label="$1"; shift
  if "$@" >/dev/null 2>&1; then
    echo "[PASS] $label"
    ((PASS++)) || true
  else
    echo "[FAIL] $label"
    ((FAIL++)) || true
  fi
}

check_fail() {
  local label="$1 (expect failure)"; shift
  if ! "$@" >/dev/null 2>&1; then
    echo "[PASS] $label"
    ((PASS++)) || true
  else
    echo "[FAIL] $label"
    ((FAIL++)) || true
  fi
}

# ── Syntax ────────────────────────────────────────────────────────────────────
check   "arena bash syntax"          bash -n arena
check   "verify.sh bash syntax"      bash -n scripts/verify.sh

# ── Help ─────────────────────────────────────────────────────────────────────
check   "arena help"                 ./arena help
check   "arena --help"               ./arena --help
check   "arena -h"                   ./arena -h

# ── Error paths (no docker needed) ───────────────────────────────────────────
check_fail "unknown command fails"        ./arena unknown-command-xyz
check_fail "run --only invalid fails"     ./arena run --only not-a-valid-model
check_fail "run nonexistent input fails"  ./arena run nonexistent-input-xyz-99
check_fail "report nonexistent run fails" ./arena report nonexistent-run-xyz-99

# ── inputs/ structure ─────────────────────────────────────────────────────────
echo
echo "=== Input directory structure ==="
for dir in inputs/*/; do
  name=$(basename "$dir")
  check "inputs/$name has prompt.md" test -f "$dir/prompt.md"
done
check "_smoke prompt exists" test -f "inputs/_smoke/prompt.md"

# ── Summary ───────────────────────────────────────────────────────────────────
echo
echo "Result: PASS=$PASS  FAIL=$FAIL"
[[ $FAIL -eq 0 ]]
