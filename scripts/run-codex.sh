#!/usr/bin/env bash
# Run Codex with a 2-hour timeout.
# --dangerously-bypass-approvals-and-sandbox: bypass sandbox + approvals
#   (default sandbox blocks network access — required for web tasks)
# --skip-git-repo-check: allow starting in a non-git directory

set -u
cd "$(dirname "$0")/.."

echo "[$(date '+%H:%M:%S')] Codex starting (2h timeout)"

docker compose exec -T codex bash -c '
  cd /workspace
  timeout 2h codex exec \
    --skip-git-repo-check \
    --dangerously-bypass-approvals-and-sandbox \
    "$(cat /prompts/url-shortener.md)" \
    2>&1 | tee /workspace/session.log
  echo "[exit code: $?]" >> /workspace/session.log
'

echo "[$(date '+%H:%M:%S')] Codex finished"
echo "  session log:      ./workspace/codex/session.log"
echo "  conversation:     ./auth/codex/sessions/*.jsonl"
echo "  output files:     ./workspace/codex/"
