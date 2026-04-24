#!/usr/bin/env bash
# Run all CI-safe tests (no docker build, no credentials required).
# Usage: bash tests/run-ci.sh
set -euo pipefail
cd "$(dirname "$0")/.."

FAILED=()

run_suite() {
  local name="$1"; shift
  printf '\n══════════════════════════════════════════\n'
  printf '  %s\n' "$name"
  printf '══════════════════════════════════════════\n'
  if "$@"; then
    printf '  → PASS\n'
  else
    printf '  → FAIL\n'
    FAILED+=("$name")
  fi
}

run_suite "CLI smoke tests"        bash tests/test_arena_cli.sh
run_suite "Docker config"          bash tests/test_docker_config.sh
run_suite "Python: arena_status"   python3 -m pytest tests/test_arena_status.py -v
run_suite "Python: arena_report"   python3 -m pytest tests/test_arena_report.py -v

printf '\n══════════════════════════════════════════\n'
if [[ ${#FAILED[@]} -eq 0 ]]; then
  printf '  All suites passed.\n'
else
  printf '  FAILED suites: %s\n' "${FAILED[*]}"
  exit 1
fi
