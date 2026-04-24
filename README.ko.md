[English](README.md) | [한국어](README.ko.md)

# Agent Arena

**Claude Code**와 **Codex**를 격리된 Docker 컨테이너에서 동시에 실행하고, 동일한 코딩 태스크에 대한 결과를 정성적으로 비교하는 평가 환경입니다.

두 모델은 동일한 프롬프트, 동일하게 사전 설치된 도구, 동일한 시간 제한 아래에서 실행됩니다. 실행 결과(생성된 코드 + 전체 대화 로그)는 매 실행마다 아카이브되어 나중에 비교할 수 있습니다.

## 디렉토리 구조

```
agent-arena/
├── Dockerfile               # 멀티스테이지: base → claude / codex
├── docker-compose.yml       # 두 서비스 병렬 정의
├── prompts/
│   └── url-shortener.md     # 샘플 프롬프트 (양쪽 동일)
├── .env.sample              # 환경 변수 템플릿
├── scripts/
│   ├── run-claude.sh        # Claude Code 실행 (인터랙티브)
│   ├── run-codex.sh         # Codex 실행 (인터랙티브)
│   ├── run-both.sh          # 양쪽 병렬 실행
│   ├── verify.sh            # 컨테이너 환경 검증
│   ├── archive.sh           # 실행 결과를 results/run-N/ 에 보존
│   └── reset.sh             # 다음 실행을 위한 워크스페이스 초기화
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
        │   └── conversation.txt
        ├── codex/
        │   ├── workspace/   # Codex가 생성한 파일
        │   └── conversation.txt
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

### 1. 환경 변수 파일 생성

```bash
cp .env.sample .env
```

모델별로 인증 방식 중 하나를 선택하세요 (API 키 권장):

**Claude Code**
- **방법 A — API 키 (권장):** `.env`에 `ANTHROPIC_API_KEY` 설정
- **방법 B — OAuth:** 키를 비워두고 아래 3단계에서 수동 로그인

**Codex**
- **방법 A — API 키 (권장):** `.env`에 `OPENAI_API_KEY` 설정
- **방법 B — OAuth:** 키를 비워두고 아래 3단계에서 수동 로그인

### 2. 이미지 빌드 (최초 1회, 약 15–20분 소요)

```bash
export UID=$(id -u) GID=$(id -g)
docker compose build
```

Playwright Chromium이 포함되어 이미지가 2–3 GB 정도입니다.

### 3. 컨테이너 기동

```bash
docker compose up -d
```

두 컨테이너 모두 `sleep infinity`로 대기합니다. 로그인과 실행은 `exec`로 진행합니다.

### 4. OAuth 로그인 (API 키 사용 시 생략)

localhost 콜백 포트 충돌 방지를 위해 **순차적으로** 로그인합니다.

**Claude Code 먼저:**

```bash
docker exec -it arena-claude bash
claude auth login
# 터미널에 출력된 URL을 호스트 브라우저에서 열고 인증 완료
# 토큰이 ./auth/claude/ 에 저장 — 컨테이너 재시작 후에도 유지됨
exit
```

**그 다음 Codex:**

```bash
docker exec -it arena-codex bash
codex login
# 터미널에 출력된 URL을 호스트 브라우저에서 열고 인증 완료
# 토큰이 ./auth/codex/ 에 저장
exit
```

### 5. 환경 검증

```bash
docker compose exec claude bash /scripts/verify.sh
docker compose exec codex  bash /scripts/verify.sh
```

`[FAIL]` 항목이 없으면 준비 완료입니다.

## 평가 실행

### 인터랙티브 방식 (권장)

두 개의 터미널 창을 열고 각 컨테이너에 직접 접속합니다:

```bash
# 터미널 1
docker exec -it arena-claude bash

# 터미널 2
docker exec -it arena-codex bash
```

각 컨테이너 안에서 자동 승인 모드로 모델을 실행합니다:

```bash
# Claude Code (arena-claude 내부)
claude --dangerously-skip-permissions

# Codex (arena-codex 내부)
codex --dangerously-bypass-approvals-and-sandbox
```

`prompts/url-shortener.md`의 내용을 프롬프트에 붙여넣거나, 직접 파일로 전달할 수 있습니다:

```bash
# Claude Code
claude --dangerously-skip-permissions -p "$(cat /prompts/url-shortener.md)"

# Codex
codex --dangerously-bypass-approvals-and-sandbox "$(cat /prompts/url-shortener.md)"
```

### 비대화형 방식 (2시간 timeout)

```bash
./scripts/run-both.sh       # 양쪽 병렬 실행
./scripts/run-claude.sh     # Claude Code만
./scripts/run-codex.sh      # Codex만
```

## 결과 아카이브 및 초기화

실행 완료 후 결과를 보존한 뒤 초기화합니다:

```bash
./scripts/archive.sh   # 워크스페이스 + 대화 로그를 results/run-N/ 에 복사
./scripts/reset.sh     # 워크스페이스와 세션 히스토리 삭제
```

`results/run-N/` 포함 내용:
- `claude/workspace/` — Claude Code가 생성한 파일
- `codex/workspace/` — Codex가 생성한 파일
- `claude/conversation.txt` — 사람이 읽을 수 있는 대화 로그
- `codex/conversation.txt` — 사람이 읽을 수 있는 대화 로그
- `meta.txt` — 실행 시각과 CLI 버전 정보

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

1. **OAuth 로그인은 반드시 순차적으로.** 동시에 진행하면 localhost 콜백 포트가 충돌할 수 있습니다.
2. **`network_mode: host`** — OAuth 콜백과 외부 웹 요청 모두 호스트 네트워크 스택을 통합니다.
3. **Codex ChatGPT Memory**는 서버 사이드 기능으로 컨테이너로 격리되지 않습니다. 평가 순수성을 원한다면 실행 전에 ChatGPT 설정에서 Memory를 삭제하세요.
4. **Playwright**는 `--with-deps`로 설치되어 컨테이너 내부에서 시스템 라이브러리 의존성이 충족됩니다.

## 정리

```bash
# 컨테이너 중지 및 삭제 (이미지 유지)
docker compose down

# 이미지까지 삭제
docker compose down --rmi all

# 워크스페이스만 초기화 (auth 토큰 유지)
rm -rf workspace/claude/* workspace/codex/*

# 완전 초기화 (재로그인 필요)
rm -rf auth/claude/* auth/codex/* workspace/claude/* workspace/codex/*
```
