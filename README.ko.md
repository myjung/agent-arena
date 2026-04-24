[English](README.md) | [한국어](README.ko.md)

# Agent Arena

[![CI](https://github.com/YOUR_USERNAME/agent-arena/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/agent-arena/actions/workflows/ci.yml)

**Claude Code**와 **Codex**를 격리된 Docker 컨테이너에서 동시에 실행하고, 동일한 코딩 태스크에 대한 결과를 정성적으로 비교하는 평가 환경입니다.

두 모델은 동일한 프롬프트, 동일하게 사전 설치된 도구, 동일한 시간 제한 아래에서 실행됩니다. 실행 결과(생성된 코드 + 전체 대화 로그)는 매 실행마다 아카이브되어 나중에 비교할 수 있습니다.

## 요구사항

| 항목 | 설명 |
|---|---|
| **Linux** (권장) 또는 macOS / WSL2 | `network_mode: host`는 Linux에서 가장 안정적으로 동작합니다. macOS에서는 Docker Desktop 네트워크 스택 특성상 OAuth 콜백이 다르게 동작할 수 있습니다. |
| **Docker Engine ≥ 24** + **Docker Compose v2** | `docker compose`(공백 포함, `docker-compose` 아님)가 필요합니다. `docker compose version`으로 확인. |
| **bash ≥ 4** | `arena` CLI 실행에 필요합니다. macOS 기본 bash는 v3 — `brew install bash`로 업그레이드하세요. |
| **rsync** | `arena run` 시 워크스페이스 시드에 사용됩니다. 대부분의 Linux에 기본 설치. |
| **Python ≥ 3.10** (호스트) | `arena status`, `arena archive` 명령이 호스트에서 `scripts/arena_status.py`, `scripts/arena_report.py`를 호출합니다. |
| **여유 디스크 ~7 GB** | Docker 이미지 2개, 각 ~3 GB (Playwright Chromium 포함). |
| **RAM 4 GB 이상** (권장) | 두 컨테이너가 동시에 Playwright Chromium을 구동할 수 있습니다. |
| **네트워크** | `network_mode: host` — 두 컨테이너가 호스트 네트워크 스택을 공유합니다. OAuth 콜백 및 웹 접근에 필수. |

## 디렉토리 구조

```
agent-arena/
├── arena                    # 단일 CLI: build / up / verify / run / archive / reset
├── Dockerfile               # 멀티스테이지: base → claude / codex
├── docker-compose.yml       # 두 서비스 병렬 정의
├── inputs/                  # 평가 입력 — 테스트별 디렉토리 하나
│   ├── url-shortener/
│   │   └── prompt.md        # 단순 프롬프트, 빈 워크스페이스
│   └── refactor-fastapi/
│       ├── prompt.md
│       └── initial_workspace/   # 실행 전 workspace/<agent>/ 로 복사됨
│           ├── app.py
│           ├── tests/
│           ├── AGENTS.md        # 에이전트별 지시 (옵션)
│           └── CLAUDE.md        # 아래 주의사항 참고
├── .env.sample              # 환경 변수 템플릿
├── scripts/
│   └── verify.sh            # 컨테이너 내부 환경 검증 (/scripts/ 로 마운트)
├── auth/                    # OAuth 토큰 — gitignore됨, 볼륨으로 유지
│   ├── claude/
│   └── codex/
├── workspace/               # 실행 중 작업 디렉토리 — gitignore됨
│   ├── claude/
│   └── codex/
└── results/                 # 실행 결과 아카이브 — gitignore됨
    └── run-01/
        ├── claude/
        │   ├── workspace/   # Claude Code가 생성한 파일
        │   └── session.jsonl
        ├── codex/
        │   ├── workspace/   # Codex가 생성한 파일
        │   └── session.jsonl
        └── meta.txt
```

## 사전 설치된 도구 (두 컨테이너 공통)

| 카테고리 | 패키지 / 바이너리 |
|---|---|
| Python 3.12 | `requests`, `httpx`, `curl_cffi`, `fastapi`, `uvicorn`, `playwright`, `beautifulsoup4`, `lxml`, `pytest` |
| Node.js 20 | `npm` |
| Python 도구 | `uv` |
| 브라우저 | Playwright Chromium (`/opt/ms-playwright`) |
| 셸 유틸리티 | `git`, `curl`, `wget`, `jq`, `ripgrep`, `vim`, `tree` |

모델이 환경 설치에 시간을 낭비하지 않도록 전부 미리 설치되어 있습니다.

## 설정

### 1. 환경 변수 템플릿 복사

```bash
cp .env.sample .env
```

이 시점에선 토큰/키 값은 비워두세요 — 이후 단계에서 채웁니다.

### 2. 이미지 빌드 (최초 1회, 약 15–20분 소요)

```bash
./arena build
```

Playwright Chromium이 포함되어 이미지가 2–3 GB 정도입니다.

### 3. 컨테이너 기동

```bash
./arena up
```

두 컨테이너 모두 `sleep infinity`로 대기합니다. 로그인과 실행은 `exec`로 진행합니다.

### 4. 인증

모델별로 방식 하나를 선택하세요.

**Claude Code — 구독 OAuth (Pro/Max 사용자 권장):**

```bash
./arena login claude
# 1. 출력되는 URL을 브라우저에서 열고 로그인.
# 2. 페이지에 표시된 authorization code를 복사.
# 3. 터미널 프롬프트에 붙여넣기.
# 4. `sk-ant-oat01-` 로 시작하는 1년짜리 long-lived 토큰이 출력됨.
# 5. 그 토큰을 .env 의 `CLAUDE_CODE_OAUTH_TOKEN=...` 에 붙여넣기.
# 6. `./arena down && ./arena up` 으로 env var 반영을 위해 재기동.
```

또는 API 키 (사용량 과금): `.env`에 `ANTHROPIC_API_KEY` 설정 후 재기동.

**Codex — ChatGPT OAuth (ChatGPT Plus 사용자 권장):**

```bash
./arena login codex
# 브라우저에서 URL을 따라 로그인. 자격증명은 ./auth/codex/ 에 저장되어
# 재빌드 후에도 유지됨 — 수동 복사/붙여넣기 불필요.
```

또는 API 키: `.env`에 `OPENAI_API_KEY` 설정.

### 5. 환경 검증

```bash
./arena verify
```

두 모델 모두 `[FAIL]` 항목이 없으면 준비 완료입니다.

자격증명은 `./arena down`, `./arena up`, `./arena build` 를 거쳐도 유지되므로
재빌드 후 재인증할 필요가 없습니다.

## 입력 (inputs)

입력은 `inputs/` 아래의 디렉토리 하나이며 다음을 포함합니다:

- `prompt.md` — 두 모델 모두에게 동일하게 전달되는 프롬프트 (**필수**)
- `initial_workspace/` — 실행 시작 전에 `workspace/<agent>/` 로 복사되는 시드 파일.
  픽스처, 부분 작성된 코드, 수정 대상 기존 프로젝트 등에 사용 (**옵션**)

시드 복사는 additive (`rsync` without `--delete`) 이므로, 깨끗한 상태에서
시작하려면 `./arena reset` 을 먼저 실행하세요.

**주의 — `initial_workspace/` 안의 `CLAUDE.md` / `AGENTS.md`.**
Claude Code는 `CLAUDE.md` 를, Codex는 `AGENTS.md` 를 에이전트별 지시 문서로
자동 인식합니다. 두 파일의 내용이 서로 다르면 두 에이전트가 사실상 다른
문제를 푸는 셈이 되어 비교의 의미가 사라집니다. 에이전트별 지시를 의도적으로
다르게 테스트하는 경우가 아니라면, 두 파일의 내용은 동일하게 유지하거나
서로를 참조하게 하세요 (예: `inputs/refactor-fastapi/` 참고).

## 평가 실행

```bash
./arena run                              # 양쪽 병렬 실행, 기본 입력, 2시간 timeout
./arena run --only claude                # 한쪽만 실행
./arena run url-shortener                # inputs/ 하위 디렉토리 이름으로 지정
./arena run refactor-fastapi             # initial_workspace 시드가 있는 입력
```

### 모델 / effort override

플래그를 생략하면 각 CLI의 기본값이 사용됩니다. 에이전트별로 override 가능:

| 플래그 | 허용 값 | 전달 경로 |
|---|---|---|
| `--claude-model <alias\|id>` | `opus`, `sonnet`, 또는 `claude-opus-4-7` 같은 full id | `claude --model` |
| `--claude-effort <level>` | `low`, `medium`, `high`, `xhigh`, `max` | `claude --effort` |
| `--codex-model <id>` | 예: `gpt-5-codex` | `codex exec --model` |
| `--codex-effort <level>` | `minimal`, `low`, `medium`, `high` | `codex exec -c model_reasoning_effort=...` |

예시:

```bash
./arena run refactor-fastapi \
  --claude-model opus --claude-effort high \
  --codex-model  gpt-5-codex --codex-effort high
```

선택된 값은 `results/run-N/meta.txt` 에 실행시간, exit code와 함께 기록됩니다.

헤드리스 실행 로그는 `claude-run.log`, `codex-run.log` 에 저장되며, 실시간 워크스페이스
활동은 `workspace/<model>/session.log` 에서 확인할 수 있습니다.

인터랙티브 디버깅이 필요하면 컨테이너에 직접 접속해서 CLI를 수동 실행하세요:

```bash
docker exec -it arena-claude bash
docker exec -it arena-codex  bash
```

내부에서 동일한 프롬프트로 자동 승인 모드 실행:

```bash
claude --dangerously-skip-permissions -p "$(cat /inputs/url-shortener/prompt.md)"
codex  --dangerously-bypass-approvals-and-sandbox "$(cat /inputs/url-shortener/prompt.md)"
```

## 실행 중 모니터링

긴 작업(도구 루프, 수 시간짜리 태스크) 도중에 `docker exec` 으로 직접 들어가지
않고도 진행 상황을 확인할 수 있습니다. `./arena status` 는 각 컨테이너 내부의
세션 JSONL을 파싱해서 에이전트별 한 줄 요약을 출력합니다:

```bash
./arena status
# claude  elapsed=12m03s  events=47  tools=11  chars=3842  tokens=in:82.1k/out:4.2k  last=tool:Edit (3s ago)
# codex   elapsed=12m03s  events=119 tools=23  chars=5117  tokens=in:194.0k/out:8.8k last=tool:function_call (1s ago)

./arena status --watch          # 3초마다 갱신, Ctrl-C 로 종료
./arena status --watch 10       # 10초마다 갱신

./arena status --tail           # 최근 10개 assistant text + tool call (양쪽)
./arena status --tail claude    # 한쪽만
./arena status --tail --tail-n 30
```

JSONL 파일만 읽으므로 실행 중인 에이전트에 영향이 없습니다.

## 결과 아카이브 및 초기화

```bash
./arena archive   # 최근 실행 결과를 results/run-N/ 에 스냅샷
./arena report    # results/run-N/report.md 출력 (기본값: 가장 최근 run)
./arena report 03 # 특정 run 지정 ("03", "run-03", 또는 경로 허용)
./arena reset     # 워크스페이스와 컨테이너 내부 세션 히스토리 삭제
```

`results/run-N/` 포함 내용:
- `claude/workspace/` — Claude Code가 생성한 파일
- `codex/workspace/` — Codex가 생성한 파일
- `claude/session.jsonl`, `codex/session.jsonl` — 원본 대화 로그
- `meta.txt` — 입력 이름, 에이전트별 model/effort/실행시간/exit code, CLI 버전,
  아카이브/시작 시각
- `report.md` — archive 시 자동 생성되는 마크다운 요약: 에이전트별 모델,
  실행시간, 도구/토큰 카운트, 워크스페이스 파일 트리. `./arena report` 는
  이 파일을 그대로 `cat` 합니다.

## 주요 플래그

**Claude Code**

| 플래그 | 설명 |
|---|---|
| `--dangerously-skip-permissions` | 모든 도구 사용 승인 우회 (컨테이너 격리 전제하에 안전) |
| `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` | Auto Memory 비활성화 (Dockerfile에 설정 — 평가 격리 목적) |

**Codex**

| 플래그 | 설명 |
|---|---|
| `--dangerously-bypass-approvals-and-sandbox` | 샌드박스 + 승인 전부 우회 (기본 샌드박스는 네트워크 차단 → 웹 접근 불가) |
| `--skip-git-repo-check` | git 저장소가 아닌 디렉토리에서도 시작 허용 |

## 주의사항

1. **OAuth 로그인은 반드시 순차적으로.** `./arena login` (인자 없이)은 claude → codex 순서를 자동으로 보장합니다.
2. **`network_mode: host`** — OAuth 콜백과 외부 웹 요청 모두 호스트 네트워크 스택을 통합니다.
3. **Codex ChatGPT Memory**는 서버 사이드 기능으로 컨테이너로 격리되지 않습니다. 평가 순수성을 원한다면 실행 전에 ChatGPT 설정에서 Memory를 삭제하세요.
4. **Playwright**는 `--with-deps`로 설치되어 컨테이너 내부에서 시스템 라이브러리 의존성이 충족됩니다.

## 정리

```bash
./arena down                    # 컨테이너 중지 및 삭제 (이미지 유지)
docker compose down --rmi all   # 이미지까지 삭제
./arena reset                   # 워크스페이스 초기화 (auth 토큰 유지)

# 완전 초기화 (재로그인 필요)
rm -rf auth/claude/* auth/codex/* workspace/claude/* workspace/codex/*
```

## 테스트

### 경량 CI (자격증명 불필요, docker 빌드 불필요)

push 시마다 GitHub Actions에서 자동 실행되며, 로컬에서도 바로 실행 가능합니다:

```bash
bash tests/run-ci.sh
```

검증 범위:
- `arena` bash 구문 검사 + 오류 경로 스모크 테스트
- `inputs/` 디렉토리 구조 검증
- `docker compose config` (compose YAML 파싱, 데몬 빌드 불필요)
- `arena_status.py`, `arena_report.py` 파서에 대한 pytest 유닛 테스트

### 풀 E2E 테스트 (자격증명 + 실행 중인 컨테이너 필요)

전체 파이프라인을 엔드투엔드로 검증합니다: build → up → verify → run → archive → 아티팩트 확인.

```bash
./arena test
```

`inputs/_smoke/prompt.md`의 간단한 스모크 프롬프트를 에이전트당 10분 타임아웃으로 실행하고, 워크스페이스·세션 로그·리포트가 모두 생성되었는지 확인합니다. 최초 환경 구성 후 또는 하네스 구조 변경 후에 한 번 실행하세요.

> **참고:** `./arena test`는 컨테이너를 실행 상태로 유지하고 `results/run-N/` 디렉토리를 생성합니다.
> 초기 상태로 돌아가려면 `./arena down`과 `./arena reset`을 실행하세요.
