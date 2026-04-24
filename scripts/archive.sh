#!/usr/bin/env bash
# Save the current run output to results/run-N/
# Copies workspace files + session JSONL + human-readable conversation logs

set -euo pipefail
cd "$(dirname "$0")/.."

# determine run number
N=1
while [[ -d "results/run-$(printf '%02d' $N)" ]]; do ((N++)); done
RUN_DIR="results/run-$(printf '%02d' $N)"

echo "[$(date '+%H:%M:%S')] Archiving → $RUN_DIR"
mkdir -p "$RUN_DIR/claude" "$RUN_DIR/codex"

# ── workspace files ───────────────────────────────────────────────────────────
rsync -a \
  --exclude='.venv/' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  workspace/claude/ "$RUN_DIR/claude/workspace/" 2>/dev/null || true

rsync -a \
  --exclude='.venv/' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  workspace/codex/ "$RUN_DIR/codex/workspace/" 2>/dev/null || true

# ── session JSONL extraction ──────────────────────────────────────────────────
echo "  extracting session files..."

# Claude: largest file = main session
CLAUDE_SESSION=$(docker compose exec claude bash -c \
  'ls -S /home/ubuntu/.claude/projects/-workspace/*.jsonl 2>/dev/null | head -1' \
  2>/dev/null | tr -d '\r')
if [[ -n "$CLAUDE_SESSION" ]]; then
  docker compose cp "claude:$CLAUDE_SESSION" "$RUN_DIR/claude/session.jsonl" 2>/dev/null || true
fi

# Codex: most recent file
CODEX_SESSION=$(docker compose exec codex bash -c \
  'find /home/ubuntu/.codex/sessions -name "*.jsonl" | sort | tail -1' \
  2>/dev/null | tr -d '\r')
if [[ -n "$CODEX_SESSION" ]]; then
  docker compose cp "codex:$CODEX_SESSION" "$RUN_DIR/codex/session.jsonl" 2>/dev/null || true
fi

# ── convert to human-readable conversation logs ───────────────────────────────
echo "  converting conversation logs..."

# Claude conversation
if [[ -f "$RUN_DIR/claude/session.jsonl" ]]; then
  jq -r '
    select(.type == "user" or .type == "assistant") |
    if .type == "user" then
      "\n[USER]\n" + (
        if (.message.content | type) == "array"
        then (.message.content[] | select(.type == "text") | .text)
        else (.message.content // "") end
      )
    else
      (if (.message.content | type) == "array"
       then .message.content[]
       else {type: "text", text: (.message.content // "")} end) |
      if .type == "text" and (.text // "") != "" then
        "\n[ASSISTANT]\n" + .text
      elif .type == "tool_use" then
        "\n[TOOL: " + .name + "]\n" + (.input | tostring | .[0:500])
      elif .type == "tool_result" then
        "[RESULT] " + (
          if (.content | type) == "array"
          then (.content[] | select(.type == "text") | .text) | .[0:400]
          else (.content // "") | .[0:400] end
        )
      else empty end
    end
  ' "$RUN_DIR/claude/session.jsonl" > "$RUN_DIR/claude/conversation.txt" 2>/dev/null || true
fi

# Codex conversation
if [[ -f "$RUN_DIR/codex/session.jsonl" ]]; then
  jq -r '
    select(.type == "response_item") | .payload |
    if .type == "message" then
      if .role == "user" then
        "\n[USER]\n" + (
          if (.content | type) == "array"
          then (.content[] | select(.type == "input_text") | .text)
          else (.content // "") end
        )
      elif .role == "assistant" then
        if (.content | type) == "array"
        then (.content[] |
          if .type == "output_text" then "\n[ASSISTANT]\n" + .text
          else empty end)
        else "\n[ASSISTANT]\n" + (.content // "") end
      else empty end
    elif .type == "function_call" then
      "\n[TOOL: " + .name + "]\n" + (.arguments // "" | .[0:500])
    elif .type == "function_call_output" then
      "[RESULT] " + (.output // "" | .[0:400])
    elif .type == "reasoning" then
      "\n[THINKING]\n" + (
        if (.summary | type) == "array"
        then (.summary | map(.text) | join(" ") | .[0:400])
        else "" end
      )
    else empty end
  ' "$RUN_DIR/codex/session.jsonl" > "$RUN_DIR/codex/conversation.txt" 2>/dev/null || true
fi

# ── metadata ──────────────────────────────────────────────────────────────────
cat > "$RUN_DIR/meta.txt" <<META
run:       $N
timestamp: $(date '+%Y-%m-%d %H:%M:%S')
claude:    $(docker compose exec claude claude --version 2>/dev/null | head -1 || echo '?')
codex:     $(docker compose exec codex codex --version 2>/dev/null | head -1 || echo '?')
META

echo "[$(date '+%H:%M:%S')] Done: $RUN_DIR"
echo "  $(find "$RUN_DIR" -type f | wc -l) files"
find "$RUN_DIR" -type f | sed 's|^|    |'
