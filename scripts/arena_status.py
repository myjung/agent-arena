#!/usr/bin/env python3
"""Summarize the live session JSONL of each agent.

Runs on the host and uses `docker compose exec` to read the newest session
file inside each container. Output is one line per agent (default) or a
chronological dump of recent assistant output + tool calls (--tail).

JSONL shapes handled:

  Claude (/home/ubuntu/.claude/projects/-workspace/*.jsonl)
    type=assistant, message={content:[{type:text|thinking|tool_use,...}],
                             usage:{input_tokens,output_tokens,
                                    cache_creation_input_tokens,
                                    cache_read_input_tokens}}

  Codex  (/home/ubuntu/.codex/sessions/**/*.jsonl)
    type=response_item,
      payload.type=message,role=assistant,content=[{type:output_text,text}]
      payload.type=function_call|custom_tool_call, name
    type=event_msg,
      payload.type=token_count,
        info.total_token_usage={input_tokens,output_tokens,...}
      payload.type=agent_message, message
      payload.type=task_complete
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

AGENTS = ("claude", "codex")

# Shell snippet to print the most recently modified JSONL for each agent.
LATEST_CMD = {
    "claude": "ls -t /home/ubuntu/.claude/projects/-workspace/*.jsonl 2>/dev/null | head -1",
    "codex":  "find /home/ubuntu/.codex/sessions -name '*.jsonl' -printf '%T@ %p\\n' "
              "2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-",
}


def _exec(agent: str, cmd: str) -> subprocess.CompletedProcess:
    # docker compose uses the service name (claude/codex), not container name.
    return subprocess.run(
        ["docker", "compose", "exec", "-T", agent, "bash", "-c", cmd],
        capture_output=True, text=True, check=False,
    )


def latest_session_path(agent: str) -> str | None:
    r = _exec(agent, LATEST_CMD[agent])
    path = r.stdout.strip()
    return path or None


def read_session(agent: str, path: str) -> list[dict]:
    r = _exec(agent, f"cat {path}")
    if r.returncode != 0:
        return []
    out = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def _parse_ts(ts: str | None):
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def summarize_claude(events: list[dict]) -> dict:
    s = dict(events=0, chars=0, tool_calls=0, in_tokens=0, out_tokens=0,
             first_ts=None, last_ts=None, last_event=None)
    for e in events:
        s["events"] += 1
        ts = _parse_ts(e.get("timestamp"))
        if ts:
            s["first_ts"] = s["first_ts"] or ts
            s["last_ts"] = ts
        if e.get("type") == "assistant":
            msg = e.get("message") or {}
            for c in msg.get("content") or []:
                if not isinstance(c, dict):
                    continue
                kind = c.get("type")
                if kind == "text":
                    s["chars"] += len(c.get("text", ""))
                    s["last_event"] = "text"
                elif kind == "tool_use":
                    s["tool_calls"] += 1
                    s["last_event"] = f"tool:{c.get('name', '?')}"
            usage = msg.get("usage") or {}
            s["in_tokens"] = (
                usage.get("input_tokens", 0)
                + usage.get("cache_read_input_tokens", 0)
                + usage.get("cache_creation_input_tokens", 0)
                or s["in_tokens"]
            )
            s["out_tokens"] += usage.get("output_tokens", 0)
    return s


def summarize_codex(events: list[dict]) -> dict:
    s = dict(events=0, chars=0, tool_calls=0, in_tokens=0, out_tokens=0,
             first_ts=None, last_ts=None, last_event=None)
    for e in events:
        s["events"] += 1
        ts = _parse_ts(e.get("timestamp"))
        if ts:
            s["first_ts"] = s["first_ts"] or ts
            s["last_ts"] = ts
        t = e.get("type")
        p = e.get("payload") or {}
        pt = p.get("type")
        if t == "response_item":
            if pt == "message" and p.get("role") == "assistant":
                for c in p.get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "output_text":
                        s["chars"] += len(c.get("text", ""))
                        s["last_event"] = "text"
            elif pt in ("function_call", "custom_tool_call"):
                s["tool_calls"] += 1
                s["last_event"] = f"tool:{p.get('name', '?')}"
        elif t == "event_msg":
            if pt == "token_count":
                info = p.get("info") or {}
                total = info.get("total_token_usage") or {}
                if total:
                    s["in_tokens"] = total.get("input_tokens", s["in_tokens"])
                    s["out_tokens"] = total.get("output_tokens", s["out_tokens"])
            elif pt == "task_complete":
                s["last_event"] = "done"
    return s


SUMMARIZE = {"claude": summarize_claude, "codex": summarize_codex}


def _fmt_elapsed(first, last) -> str:
    if not first or not last:
        return "--"
    secs = int((last - first).total_seconds())
    h, m, s = secs // 3600, (secs % 3600) // 60, secs % 60
    if h:
        return f"{h}h{m:02d}m"
    if m:
        return f"{m}m{s:02d}s"
    return f"{s}s"


def _fmt_ago(last) -> str:
    if not last:
        return "--"
    delta = int((datetime.now(timezone.utc) - last).total_seconds())
    if delta < 60:
        return f"{delta}s ago"
    if delta < 3600:
        return f"{delta // 60}m ago"
    return f"{delta // 3600}h ago"


def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}k"
    return str(n)


def print_summary() -> None:
    for agent in AGENTS:
        path = latest_session_path(agent)
        if not path:
            print(f"{agent:<7} no active session")
            continue
        events = read_session(agent, path)
        if not events:
            print(f"{agent:<7} session empty or unreadable ({path})")
            continue
        s = SUMMARIZE[agent](events)
        print(
            f"{agent:<7} "
            f"elapsed={_fmt_elapsed(s['first_ts'], s['last_ts'])}  "
            f"events={s['events']}  "
            f"tools={s['tool_calls']}  "
            f"chars={s['chars']}  "
            f"tokens=in:{_fmt_tokens(s['in_tokens'])}/out:{_fmt_tokens(s['out_tokens'])}  "
            f"last={s['last_event'] or '-'} ({_fmt_ago(s['last_ts'])})"
        )


def _iter_tail_claude(events: list[dict]):
    for e in events:
        if e.get("type") != "assistant":
            continue
        ts = e.get("timestamp", "")
        for c in (e.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            k = c.get("type")
            if k == "text":
                yield ts, "text", c.get("text", "")
            elif k == "tool_use":
                yield ts, "tool", f"{c.get('name', '?')}({json.dumps(c.get('input') or {})[:120]})"


def _iter_tail_codex(events: list[dict]):
    for e in events:
        t = e.get("type")
        p = e.get("payload") or {}
        pt = p.get("type")
        ts = e.get("timestamp", "")
        if t == "response_item":
            if pt == "message" and p.get("role") == "assistant":
                for c in p.get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "output_text":
                        yield ts, "text", c.get("text", "")
            elif pt in ("function_call", "custom_tool_call"):
                args = p.get("arguments") or p.get("input") or ""
                if not isinstance(args, str):
                    args = json.dumps(args)
                yield ts, "tool", f"{p.get('name', '?')}({args[:120]})"


TAIL_ITER = {"claude": _iter_tail_claude, "codex": _iter_tail_codex}


def print_tail(agent: str, n: int) -> None:
    path = latest_session_path(agent)
    if not path:
        print(f"{agent}: no active session", file=sys.stderr)
        return
    events = read_session(agent, path)
    items = list(TAIL_ITER[agent](events))
    for ts, kind, body in items[-n:]:
        head = f"[{ts[:19]}] {agent} {kind}"
        # Clip long text blocks to keep the terminal readable.
        body = body.replace("\n", " ")
        if len(body) > 240:
            body = body[:240] + "…"
        print(f"{head}: {body}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="arena status",
                                description="Live summary of agent sessions.")
    p.add_argument("--watch", nargs="?", const=3, type=int, metavar="SECS",
                   help="re-print every SECS seconds (default 3)")
    p.add_argument("--tail", nargs="?", const="both", metavar="AGENT",
                   help="dump recent assistant text + tool calls. "
                        "AGENT = claude | codex | both (default both)")
    p.add_argument("--tail-n", type=int, default=10,
                   help="number of recent entries when --tail is set (default 10)")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    def one_pass():
        if args.tail:
            targets = AGENTS if args.tail == "both" else (args.tail,)
            for a in targets:
                if a not in AGENTS:
                    print(f"unknown agent: {a}", file=sys.stderr)
                    return 1
                print_tail(a, args.tail_n)
        else:
            print_summary()
        return 0

    if args.watch is None:
        return one_pass()

    try:
        while True:
            os.system("clear")
            ts = datetime.now().strftime("%H:%M:%S")
            print(f"arena status @ {ts}  (refresh {args.watch}s, Ctrl-C to stop)")
            print()
            one_pass()
            time.sleep(args.watch)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
