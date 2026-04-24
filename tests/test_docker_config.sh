#!/usr/bin/env bash
# Validate docker-compose.yml and optionally Dockerfile lint.
# Requires: docker CLI (no running daemon needed for compose config).
set -euo pipefail
cd "$(dirname "$0")/.."

PASS=0; FAIL=0; SKIP=0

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

# ── docker compose config ─────────────────────────────────────────────────────
if command -v docker >/dev/null 2>&1; then
  check "docker compose config (dry-run parse)" docker compose config --quiet
else
  echo "[SKIP] docker not found — skipping docker compose config"
  ((SKIP++)) || true
fi

# ── hadolint (optional) ───────────────────────────────────────────────────────
if command -v hadolint >/dev/null 2>&1; then
  check "hadolint Dockerfile" hadolint Dockerfile
else
  echo "[SKIP] hadolint not installed — skipping Dockerfile lint"
  ((SKIP++)) || true
fi

# ── Summary ───────────────────────────────────────────────────────────────────
echo
echo "Result: PASS=$PASS  FAIL=$FAIL  SKIP=$SKIP"
[[ $FAIL -eq 0 ]]
