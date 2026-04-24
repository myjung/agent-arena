#!/usr/bin/env bash
# Reset workspace to a clean state for the next run.
# Auth volumes (login tokens) are preserved — only work artifacts are deleted.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "[$(date '+%H:%M:%S')] Resetting workspace"

# ── stop any running servers inside containers ────────────────────────────────
for svc in claude codex; do
  docker compose exec "$svc" bash -c \
    'pkill -f uvicorn 2>/dev/null; pkill -f "fastapi" 2>/dev/null; true' 2>/dev/null || true
done

# ── delete workspace files ────────────────────────────────────────────────────
rm -rf workspace/claude/*
rm -rf workspace/codex/*
echo "  workspace cleared"

# ── delete session history inside containers ──────────────────────────────────
docker compose exec claude bash -c \
  'rm -f /home/ubuntu/.claude/projects/-workspace/*.jsonl 2>/dev/null; true'
docker compose exec codex bash -c \
  'find /home/ubuntu/.codex/sessions -name "*.jsonl" -delete 2>/dev/null; true'
echo "  session history cleared"

echo "[$(date '+%H:%M:%S')] Reset complete — ready for next run"
