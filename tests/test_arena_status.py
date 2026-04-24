"""Unit tests for arena_status.py parsers (no docker required)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from arena_status import summarize_claude, summarize_codex

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


# ── Claude ────────────────────────────────────────────────────────────────────

class TestSummarizeClaude:
    def test_counts(self):
        events = load_jsonl(FIXTURES / "claude_session.jsonl")
        s = summarize_claude(events)
        assert s["events"] == 3          # user + 2 assistant events
        assert s["tool_calls"] == 1
        assert s["chars"] == 37          # "I will create hello.txt for you." + "Done."
        assert s["in_tokens"] == 650     # last non-zero: 0+650+0
        assert s["out_tokens"] == 47     # 42 + 5

    def test_empty(self):
        s = summarize_claude([])
        assert s["events"] == 0
        assert s["chars"] == 0
        assert s["tool_calls"] == 0
        assert s["in_tokens"] == 0
        assert s["out_tokens"] == 0

    def test_malformed_events_ignored(self):
        events = [
            {"type": "assistant", "message": {"content": "not-a-list", "usage": {}}},
            {"type": "assistant"},
        ]
        s = summarize_claude(events)
        assert s["events"] == 2
        assert s["chars"] == 0

    def test_last_event_tool(self):
        events = load_jsonl(FIXTURES / "claude_session.jsonl")
        s = summarize_claude(events)
        # last assistant event has only text "Done." — last_event should be "text"
        assert s["last_event"] == "text"


# ── Codex ─────────────────────────────────────────────────────────────────────

class TestSummarizeCodex:
    def test_counts(self):
        events = load_jsonl(FIXTURES / "codex_session.jsonl")
        s = summarize_codex(events)
        assert s["events"] == 6
        assert s["tool_calls"] == 1
        assert s["chars"] == 18          # "Writing hello.txt."
        assert s["in_tokens"] == 800
        assert s["out_tokens"] == 30
        assert s["last_event"] == "done"

    def test_empty(self):
        s = summarize_codex([])
        assert s["events"] == 0
        assert s["chars"] == 0

    def test_token_count_null_info_ignored(self):
        events = [
            {"type": "event_msg", "payload": {"type": "token_count", "info": None}},
        ]
        s = summarize_codex(events)
        assert s["in_tokens"] == 0
        assert s["out_tokens"] == 0
