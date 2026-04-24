#!/usr/bin/env bash
# Sanity-check the container environment before running an evaluation.
# Usage: docker compose exec <claude|codex> bash /scripts/verify.sh

set -euo pipefail

PASS="[PASS]"
FAIL="[FAIL]"
SKIP="[SKIP]"

ok=0; fail=0

check() {
  local label="$1"; shift
  if "$@" &>/dev/null; then
    echo "$PASS $label"; ((ok++)) || true
  else
    echo "$FAIL $label"; ((fail++)) || true
  fi
}

section() { echo; echo "=== $1 ==="; }

# ── 1. CLI versions ───────────────────────────────────────────────────────────
section "CLI versions"

if command -v claude &>/dev/null; then
  echo "$PASS claude  : $(claude --version 2>&1 | head -1)"
  ((ok++)) || true
elif command -v codex &>/dev/null; then
  echo "$PASS codex   : $(codex --version 2>&1 | head -1)"
  ((ok++)) || true
else
  echo "$FAIL no CLI found (claude/codex)"; ((fail++)) || true
fi

check "node" node --version
check "npm"  npm  --version
check "uv"   uv   --version

# ── 2. Python packages ────────────────────────────────────────────────────────
section "Python packages"

for pkg in fastapi uvicorn httpx requests curl_cffi playwright bs4 lxml pytest; do
  check "$pkg" python -c "import ${pkg//-/_}"
done

# ── 3. Playwright browser ─────────────────────────────────────────────────────
section "Playwright browser (Chromium headless)"

echo -n "  launching browser and loading page ... "
result=$(python - <<'PYEOF' 2>&1
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage"])
    page = browser.new_page()
    page.goto("https://example.com", timeout=15000)
    title = page.title()
    browser.close()
    print(f"OK (title={title!r})")
PYEOF
)
if echo "$result" | grep -q "^OK"; then
  echo "$result"; ((ok++)) || true
else
  echo "FAIL"; echo "    $result"; ((fail++)) || true
fi

# ── 4. Network ────────────────────────────────────────────────────────────────
section "Network"

echo -n "  example.com HTTP 200 ... "
http_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "https://example.com" || echo "000")
if [[ "$http_code" == "200" ]]; then
  echo "OK"; ((ok++)) || true
else
  echo "FAIL (HTTP $http_code)"; ((fail++)) || true
fi

# ── 5. Auth status ────────────────────────────────────────────────────────────
section "Auth status"

if command -v claude &>/dev/null; then
  if claude auth status &>/dev/null 2>&1; then
    echo "$PASS claude: logged in"
    ((ok++)) || true
  else
    echo "$SKIP claude: not logged in — run: docker exec -it arena-claude bash → claude auth login"
  fi
fi

if command -v codex &>/dev/null; then
  if codex login status &>/dev/null 2>&1; then
    echo "$PASS codex: logged in"
    ((ok++)) || true
  else
    echo "$SKIP codex: not logged in — run: docker exec -it arena-codex bash → codex login"
  fi
fi

# ── Summary ───────────────────────────────────────────────────────────────────
section "Summary"
echo "  PASS: $ok   FAIL: $fail"
[[ $fail -eq 0 ]] && echo "  Status: ready" || echo "  Status: issues found (see FAIL lines above)"
echo
