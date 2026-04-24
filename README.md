[English](README.md) | [한국어](README.ko.md)

# Agent Arena

A reproducible harness for running **Claude Code** and **Codex** side-by-side in isolated Docker containers and comparing the outputs of a concrete coding task.

Each model gets an identical prompt, identical pre-installed tools, and a time-boxed workspace. Results — generated code plus full conversation logs — are archived per run for later comparison.

## Repository layout

```
agent-arena/
├── arena                    # single CLI: build / up / verify / run / archive / reset
├── Dockerfile               # multi-stage: base → claude / codex
├── docker-compose.yml       # two parallel services
├── prompts/
│   └── url-shortener.md     # sample prompt (identical for both models)
├── .env.sample              # environment variable template
├── scripts/
│   └── verify.sh            # in-container sanity check (mounted at /scripts/)
├── auth/                    # OAuth tokens — gitignored, persisted via volume
│   ├── claude/
│   └── codex/
├── workspace/               # live working directories — gitignored
│   ├── claude/
│   └── codex/
└── results/                 # archived run outputs — gitignored
    └── run-01/
        ├── claude/
        │   ├── workspace/   # files produced by Claude Code
        │   └── session.jsonl
        ├── codex/
        │   ├── workspace/   # files produced by Codex
        │   └── session.jsonl
        └── meta.txt
```

## Pre-installed tools (both containers)

| Category | Packages / binaries |
|---|---|
| Python 3.12 | `requests`, `httpx`, `curl_cffi`, `fastapi`, `uvicorn`, `playwright`, `beautifulsoup4`, `lxml`, `pytest` |
| Node.js 20 | `npm` |
| Python tooling | `uv` |
| Browser | Playwright Chromium at `/opt/ms-playwright` |
| Shell utilities | `git`, `curl`, `wget`, `jq`, `ripgrep`, `vim`, `tree` |

Everything is pre-installed so neither model wastes time on environment setup.

## Setup

### 1. Copy and fill in environment variables

```bash
cp .env.sample .env
```

Choose one authentication method per model (API key recommended):

**Claude Code**
- **Option A — API key (recommended):** set `ANTHROPIC_API_KEY` in `.env`
- **Option B — OAuth:** leave the key blank, then log in manually (see step 3)

**Codex**
- **Option A — API key (recommended):** set `OPENAI_API_KEY` in `.env`
- **Option B — OAuth:** leave the key blank, then log in manually (see step 3)

### 2. Build images (first time only, ~15–20 min)

```bash
./arena build
```

Images are ~2–3 GB because Playwright Chromium is bundled.

### 3. Start containers

```bash
./arena up
```

Both containers idle on `sleep infinity`. Login and task execution happen via `exec`.

### 4. OAuth login (skip if using API keys)

Log in **one at a time** to avoid localhost callback port conflicts.

**Claude Code first:**

```bash
docker exec -it arena-claude bash
claude auth login
# Follow the URL printed in the terminal — open it in your host browser
# Token saved to ./auth/claude/ — survives container restarts
exit
```

**Then Codex:**

```bash
docker exec -it arena-codex bash
codex login
# Follow the URL printed in the terminal
# Token saved to ./auth/codex/
exit
```

### 5. Verify the environment

```bash
./arena verify
```

Both models should report no `[FAIL]` lines.

## Running an evaluation

```bash
./arena run                              # both models, default prompt, 2h each
./arena run --only claude                # one model only
./arena run url-shortener                # explicit prompt by name
./arena run prompts/url-shortener.md     # explicit prompt by path
```

Headless logs land in `claude-run.log` and `codex-run.log`; live in-workspace
activity is in `workspace/<model>/session.log`.

For interactive debugging, attach to a container and drive the CLI yourself:

```bash
docker exec -it arena-claude bash
docker exec -it arena-codex  bash
```

Inside, run with full auto-approve against the same prompt:

```bash
claude --dangerously-skip-permissions -p "$(cat /prompts/url-shortener.md)"
codex  --dangerously-bypass-approvals-and-sandbox "$(cat /prompts/url-shortener.md)"
```

## Archiving and resetting

```bash
./arena archive   # snapshot the latest run to results/run-N/
./arena reset     # wipe workspace + in-container session history
```

`results/run-N/` contains:
- `claude/workspace/` — files produced by Claude Code
- `codex/workspace/` — files produced by Codex
- `claude/session.jsonl`, `codex/session.jsonl` — raw conversation logs
- `meta.txt` — timestamp and CLI versions

## Key flags

**Claude Code**

| Flag | Purpose |
|---|---|
| `--dangerously-skip-permissions` | Bypass all tool-use approval prompts (safe inside the container) |
| `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` | Disable auto memory (set in Dockerfile for evaluation isolation) |

**Codex**

| Flag | Purpose |
|---|---|
| `--dangerously-bypass-approvals-and-sandbox` | Bypass sandbox + approvals (sandbox blocks network by default — required for web access) |
| `--skip-git-repo-check` | Allow starting in a non-git directory |

## Notes

1. **Log in one at a time.** Parallel OAuth login may cause localhost callback port conflicts.
2. **`network_mode: host`** — both OAuth callbacks and external web requests go through the host network stack.
3. **Codex ChatGPT Memory** is a server-side feature and is not isolated by the container. If evaluation purity matters, clear ChatGPT Memory in account settings before each run.
4. **Playwright** is pre-installed with `--with-deps` so system library dependencies are satisfied inside the container.

## Cleanup

```bash
./arena down                    # stop and remove containers (keep images)
docker compose down --rmi all   # remove images as well
./arena reset                   # wipe workspace (keep auth tokens)

# Full reset — requires re-login
rm -rf auth/claude/* auth/codex/* workspace/claude/* workspace/codex/*
```
