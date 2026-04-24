#!/usr/bin/env bash
# Run both models in parallel and wait for both to finish.
# Assumes both containers are running and authenticated.

set -u
cd "$(dirname "$0")/.."

echo "[$(date '+%H:%M:%S')] Starting both models in parallel (2h each)"
echo ""

./scripts/run-claude.sh > claude-run.log 2>&1 &
CLAUDE_PID=$!
echo "Claude Code PID: $CLAUDE_PID  (log: claude-run.log)"

./scripts/run-codex.sh > codex-run.log 2>&1 &
CODEX_PID=$!
echo "Codex PID:       $CODEX_PID  (log: codex-run.log)"

echo ""
echo "Watch live progress:"
echo "  tail -f workspace/claude/session.log"
echo "  tail -f workspace/codex/session.log"
echo ""
echo "Waiting for both to finish..."

wait $CLAUDE_PID
echo "[$(date '+%H:%M:%S')] Claude Code done (exit: $?)"

wait $CODEX_PID
echo "[$(date '+%H:%M:%S')] Codex done (exit: $?)"

echo ""
echo "Done. Check outputs:"
echo "  ls workspace/claude/"
echo "  ls workspace/codex/"
