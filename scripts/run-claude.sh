#!/usr/bin/env bash
# Run Claude Code with a 2-hour timeout.
# Executed on the host; uses docker compose exec internally.

set -u
cd "$(dirname "$0")/.."

echo "[$(date '+%H:%M:%S')] Claude Code starting (2h timeout)"

docker compose exec -T claude bash -c '
  cd /workspace
  timeout 2h claude \
    --dangerously-skip-permissions \
    -p "$(cat /prompts/url-shortener.md)" \
    2>&1 | tee /workspace/session.log
  echo "[exit code: $?]" >> /workspace/session.log
'

echo "[$(date '+%H:%M:%S')] Claude Code finished"
echo "  session log:      ./workspace/claude/session.log"
echo "  conversation:     ./auth/claude/projects/*/sessions/*.jsonl"
echo "  output files:     ./workspace/claude/"
