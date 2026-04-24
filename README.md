[English](README.md) | [한국어](README.ko.md)

# Agent Arena

A reproducible harness for running **Claude Code** and **Codex** side-by-side in isolated Docker containers and comparing the outputs of a concrete coding task.

Each model gets an identical prompt, identical pre-installed tools, and a time-boxed workspace. Results — generated code plus full conversation logs — are archived per run for later comparison.

## Repository layout

```
agent-arena/
├── Dockerfile               # multi-stage: base → claude / codex
├── docker-compose.yml       # two parallel services
├── prompts/
│   └── url-shortener.md     # sample prompt (identical for both models)
├── .env.sample              # environment variable template
├── scripts/
│   ├── run-claude.sh        # start Claude Code (interactive shell)
│   ├── run-codex.sh         # start Codex (interactive shell)
│   ├── run-both.sh          # run both in parallel
│   ├── verify.sh            # sanity-check container environment
│   ├── archive.sh           # save run output to results/run-N/
│   └── reset.sh             # wipe workspace for a clean next run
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
        │   └── conversation.txt
        ├── codex/
        │   ├── workspace/   # files produced by Codex
        │   └── conversation.txt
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
export UID=$(id -u) GID=$(id -g)
docker compose build
```

Images are ~2–3 GB because Playwright Chromium is bundled.

### 3. Start containers

```bash
docker compose up -d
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
docker compose exec claude bash /scripts/verify.sh
docker compose exec codex  bash /scripts/verify.sh
```

Both should report no `[FAIL]` lines.

## Running an evaluation

### Interactive (recommended)

Open two terminal panes and attach to each container directly so you can watch live output:

```bash
# Terminal 1
docker exec -it arena-claude bash

# Terminal 2
docker exec -it arena-codex bash
```

Inside each container, run the model with full auto-approve:

```bash
# Claude Code (inside arena-claude)
claude --dangerously-skip-permissions

# Codex (inside arena-codex)
codex --dangerously-bypass-approvals-and-sandbox
```

Paste the contents of `prompts/url-shortener.md` when prompted, or feed it directly:

```bash
# Claude Code
claude --dangerously-skip-permissions -p "$(cat /prompts/url-shortener.md)"

# Codex
codex --dangerously-bypass-approvals-and-sandbox "$(cat /prompts/url-shortener.md)"
```

### Non-interactive (headless, 2-hour timeout)

```bash
./scripts/run-both.sh       # both models in parallel
./scripts/run-claude.sh     # Claude Code only
./scripts/run-codex.sh      # Codex only
```

## Archiving and resetting

After a run, save the outputs before wiping:

```bash
./scripts/archive.sh   # copies workspace + conversation logs to results/run-N/
./scripts/reset.sh     # wipes workspace and session history for next run
```

`results/run-N/` contains:
- `claude/workspace/` — files produced by Claude Code
- `codex/workspace/` — files produced by Codex
- `claude/conversation.txt` — human-readable conversation log
- `codex/conversation.txt` — human-readable conversation log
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
# Stop and remove containers (keep images)
docker compose down

# Remove images as well
docker compose down --rmi all

# Wipe workspace only (keep auth tokens)
rm -rf workspace/claude/* workspace/codex/*

# Full reset — requires re-login
rm -rf auth/claude/* auth/codex/* workspace/claude/* workspace/codex/*
```
