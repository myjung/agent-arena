#!/usr/bin/env python3
"""Generate results/run-N/report.md from archived artifacts.

Invoked by `./arena archive` after meta.txt is written. Takes the run
directory as argv, and a small JSON blob of run metadata on stdin
(so we don't re-parse the meta.txt we just wrote).

Expected stdin JSON:
    {
      "started_at": "...", "archived_at": "...", "input": "...",
      "initial_workspace": "yes|no", "only": "both|claude|codex",
      "claude": {"version":..., "model":..., "effort":...,
                 "start":..., "end":..., "exit":..., "runtime":...},
      "codex":  { ... }
    }

Any field may be empty. Workspace file list + session summary are read
directly from the run directory.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arena_status import (
    summarize_claude, summarize_codex,
    _fmt_tokens,
)

SUMMARIZE = {"claude": summarize_claude, "codex": summarize_codex}


def read_local_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


_IGNORE_DIRS = {".venv", "__pycache__", ".pytest_cache", ".git", "node_modules"}


def list_workspace(ws: Path) -> list[Path]:
    if not ws.exists():
        return []
    return sorted(
        p for p in ws.rglob("*")
        if p.is_file() and not (set(p.parts) & _IGNORE_DIRS)
    )


def agent_section(run_dir: Path, agent: str, meta: dict) -> str:
    ws = run_dir / agent / "workspace"
    files = list_workspace(ws)
    events = read_local_jsonl(run_dir / agent / "session.jsonl")
    s = SUMMARIZE[agent](events) if events else None

    lines = [f"## {agent}", ""]
    for k in ("version", "model", "effort", "runtime", "exit"):
        v = meta.get(k)
        if v not in (None, ""):
            lines.append(f"- **{k}**: {v}")
    if s:
        lines += [
            f"- **events**: {s['events']} (tool calls: {s['tool_calls']})",
            f"- **assistant chars**: {s['chars']}",
            f"- **tokens**: in {_fmt_tokens(s['in_tokens'])} / out {_fmt_tokens(s['out_tokens'])}",
        ]
    elif (run_dir / agent / "session.jsonl").exists():
        lines.append("- _session.jsonl present but unreadable_")
    else:
        lines.append("- _no session recorded_")

    lines += ["", f"### workspace ({len(files)} files)", ""]
    if files:
        lines.append("```")
        for f in files:
            rel = f.relative_to(ws)
            size = f.stat().st_size
            lines.append(f"{size:>8}  {rel}")
        lines.append("```")
    else:
        lines.append("_(empty)_")
    lines.append("")
    return "\n".join(lines)


def generate_report(run_dir: Path, meta: dict) -> str:
    out = [f"# {run_dir.name}", ""]
    for k in ("started_at", "archived_at", "input",
             "initial_workspace", "only"):
        v = meta.get(k)
        if v not in (None, ""):
            out.append(f"- **{k}**: {v}")
    input_name = meta.get("input") or ""
    if input_name:
        out.append(f"- **prompt**: `inputs/{input_name}/prompt.md`")
    out.append("")
    out.append(agent_section(run_dir, "claude", meta.get("claude") or {}))
    out.append(agent_section(run_dir, "codex",  meta.get("codex")  or {}))
    return "\n".join(out).rstrip() + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: arena_report.py <run_dir>", file=sys.stderr)
        return 2
    run_dir = Path(argv[0])
    if not run_dir.is_dir():
        print(f"no such run dir: {run_dir}", file=sys.stderr)
        return 1

    raw = sys.stdin.read().strip()
    meta = json.loads(raw) if raw else {}

    report = generate_report(run_dir, meta)
    (run_dir / "report.md").write_text(report)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
