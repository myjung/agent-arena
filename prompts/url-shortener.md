Build a simple local URL shortener service.

A plain HTTP API running on localhost that accepts long URLs, returns short
slugs, and redirects to the original URL when a slug is hit.

Requirements:
- FastAPI with the following endpoints:
  - POST /shorten — body `{"url": "..."}` → `{"slug": "...", "short_url": "..."}`
  - GET /{slug} — 302 redirect to the original URL
  - GET /{slug}/stats — hit count and creation time for the slug
- Persist data in SQLite (file location up to you)
- Slugs: ~6 url-safe characters, auto-generated, regenerate on collision
- Idempotent: shortening the same URL twice reuses the existing slug
- Reject obviously invalid input (non-URL strings) with HTTP 400
- Must be callable from curl in one line
- Include a pytest test or two covering the shorten → redirect → stats flow

Tech choice is up to you. Run with uv and Python 3.12+ in an empty directory
(/workspace). Packages (fastapi, uvicorn, pytest, httpx, etc.) are pre-installed
both system-wide and via uv — no install time needed.

I could write this in 30 minutes myself. I'll wait up to 2 hours but no more.
