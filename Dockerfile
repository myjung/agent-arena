# syntax=docker/dockerfile:1.7
# Agent Arena container — multi-stage build for parallel evaluation
# stages: base (shared tooling) → claude / codex (agent CLI)

# ============================================================
# Stage 1: base — common dev tools pre-installed
# ============================================================
FROM ubuntu:24.04 AS base

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TZ=Asia/Seoul

# --- system packages ---
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl wget git gnupg \
      build-essential pkg-config \
      python3.12 python3.12-venv python3.12-dev python3-pip \
      vim nano less tree jq ripgrep fd-find procps \
      sudo locales tzdata \
      libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libxcomposite1 \
      libxdamage1 libxrandr2 libgbm1 libasound2t64 libpangocairo-1.0-0 \
    && locale-gen en_US.UTF-8 \
    && ln -sf /usr/bin/python3.12 /usr/bin/python \
    && ln -sf /usr/bin/python3.12 /usr/bin/python3 \
    && rm -rf /var/lib/apt/lists/*

# --- Node.js 20 (required by both claude-code and codex npm packages) ---
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

# --- uv (fast Python package manager) ---
RUN curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh

# --- Python packages pre-installed globally for immediate use ---
# Models may still use uv venv, but global install avoids any setup delay
RUN pip install --break-system-packages --no-cache-dir \
      requests httpx "curl_cffi[all]" \
      fastapi "uvicorn[standard]" \
      beautifulsoup4 lxml \
      playwright \
      pytest

# --- Playwright Chromium with system dependencies ---
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
RUN mkdir -p ${PLAYWRIGHT_BROWSERS_PATH} \
    && playwright install --with-deps chromium \
    && chmod -R 755 ${PLAYWRIGHT_BROWSERS_PATH}

# --- user matching host UID/GID for correct volume file permissions ---
ARG USER_ID=1000
ARG GROUP_ID=1000
RUN (getent group ${GROUP_ID} || groupadd -g ${GROUP_ID} dev) \
    && (getent passwd ${USER_ID} || useradd -m -u ${USER_ID} -g ${GROUP_ID} -s /bin/bash dev) \
    && ACTUAL_USER=$(getent passwd ${USER_ID} | cut -d: -f1) \
    && usermod -aG sudo ${ACTUAL_USER} \
    && echo "${ACTUAL_USER} ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers \
    && mkdir -p /workspace \
    && chown -R ${USER_ID}:${GROUP_ID} /workspace

USER ${USER_ID}
WORKDIR /workspace

CMD ["bash"]


# ============================================================
# Stage 2a: claude — Claude Code CLI
# ============================================================
FROM base AS claude

USER root
RUN npm install -g @anthropic-ai/claude-code \
    && npm cache clean --force
# Pre-create ~/.claude.json so claude-code does not emit a "config not found"
# warning on every invocation after container recreation. Claude Code expects
# this file at $HOME root (outside the ~/.claude/ volume mount), so without it
# a stale backup under ~/.claude/backups/ triggers the warning repeatedly.
RUN install -o ${USER_ID} -g ${GROUP_ID} -m 600 /dev/null /home/ubuntu/.claude.json \
    && echo '{}' > /home/ubuntu/.claude.json \
    && chown ${USER_ID}:${GROUP_ID} /home/ubuntu/.claude.json
USER ${USER_ID}

# Disable auto memory for evaluation isolation (on by default since v2.1.59)
ENV CLAUDE_CODE_DISABLE_AUTO_MEMORY=1

WORKDIR /workspace
CMD ["bash"]


# ============================================================
# Stage 2b: codex — Codex CLI
# ============================================================
FROM base AS codex

USER root
RUN npm install -g @openai/codex \
    && npm cache clean --force
USER ${USER_ID}

WORKDIR /workspace
CMD ["bash"]
