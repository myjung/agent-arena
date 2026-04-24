"""Unit tests for arena_report.py (no docker required)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from arena_report import generate_report, list_workspace

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture()
def run_dir(tmp_path):
    """Minimal run dir matching results/run-N/ layout."""
    for agent in ("claude", "codex"):
        d = tmp_path / agent
        d.mkdir()
        ws = d / "workspace"
        ws.mkdir()
        (ws / "hello.txt").write_text("hello arena\n")
        (d / "session.jsonl").write_text(
            (FIXTURES / f"{agent}_session.jsonl").read_text()
        )
    return tmp_path


BASE_META = {
    "started_at": "2026-04-24 08:00:00",
    "archived_at": "2026-04-24 08:10:00",
    "input": "url-shortener",
    "initial_workspace": "no",
    "only": "",
    "claude": {
        "version": "2.1.119", "model": "sonnet", "effort": "",
        "runtime": "5m00s", "exit": "0",
    },
    "codex": {
        "version": "0.124.0", "model": "", "effort": "",
        "runtime": "5m00s", "exit": "0",
    },
}


class TestGenerateReport:
    def test_contains_agent_sections(self, run_dir):
        report = generate_report(run_dir, BASE_META)
        assert "## claude" in report
        assert "## codex" in report

    def test_contains_workspace_file(self, run_dir):
        report = generate_report(run_dir, BASE_META)
        assert "hello.txt" in report

    def test_contains_meta_fields(self, run_dir):
        report = generate_report(run_dir, BASE_META)
        assert "url-shortener" in report
        assert "2026-04-24" in report

    def test_contains_session_stats(self, run_dir):
        report = generate_report(run_dir, BASE_META)
        # summarize_claude and summarize_codex both ran → should show event counts
        assert "events" in report
        assert "tokens" in report

    def test_no_session(self, tmp_path):
        for agent in ("claude", "codex"):
            d = tmp_path / agent
            d.mkdir()
            (d / "workspace").mkdir()
        report = generate_report(tmp_path, {})
        assert "_no session recorded_" in report

    def test_empty_workspace(self, tmp_path):
        for agent in ("claude", "codex"):
            d = tmp_path / agent
            d.mkdir()
            (d / "workspace").mkdir()
            (d / "session.jsonl").write_text(
                (FIXTURES / f"{agent}_session.jsonl").read_text()
            )
        report = generate_report(tmp_path, {})
        assert "_(empty)_" in report


class TestListWorkspace:
    def test_finds_files(self, tmp_path):
        ws = tmp_path / "workspace"
        ws.mkdir()
        (ws / "main.py").write_text("x")
        (ws / "test.py").write_text("y")
        files = list_workspace(ws)
        names = {f.name for f in files}
        assert names == {"main.py", "test.py"}

    def test_excludes_ignored_dirs(self, tmp_path):
        ws = tmp_path / "workspace"
        ws.mkdir()
        (ws / "main.py").write_text("x")
        venv = ws / ".venv" / "lib"
        venv.mkdir(parents=True)
        (venv / "pkg.py").write_text("y")
        cache = ws / "__pycache__"
        cache.mkdir()
        (cache / "main.cpython-312.pyc").write_bytes(b"")
        files = list_workspace(ws)
        names = {f.name for f in files}
        assert "main.py" in names
        assert "pkg.py" not in names
        assert "main.cpython-312.pyc" not in names

    def test_nonexistent_returns_empty(self, tmp_path):
        assert list_workspace(tmp_path / "no-such-dir") == []
