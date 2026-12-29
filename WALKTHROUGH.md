# Loop — Walkthrough

## What Was Built
- **Database & Seed (`db.py`, `seed.py`, `loop.db`)**: SQLite database with `workspace`, `user`, `social_account`, `post`, `post_variant`, `publish_job`, `metric_snapshot`, `transcript`, `caption_variant`, `insight`, and `recommendation` tables. Seeded 25 posts across 4 platforms (`instagram`, `youtube`, `tiktok`, `linkedin`) over 30 days (2 viral, 3 flopped, 20 normal) with 380 metric snapshots at 1m, 10m, 1h, 6h, and 24h, plus 25 evidence-backed recommendations.
- **Connectors (`connectors.py`)**: `PlatformConnector` abstract base class (`connect`, `upload`, `publish`, `fetch_metrics`) with `MockPlatformConnector` implementations for all 4 platforms and a logistic-like views curve responding to `hook_score` and posting hour.
- **AI Service (`ai_service.py`)**: Server-side Gemini (`gemini-2.5-flash`) integration with strict JSON schema, 1 retry on malformed output, number-grounding validation, `< 8 comparable posts` sample-size guard, and deterministic template fallback when `GEMINI_API_KEY` is missing.
- **Analytics (`analytics.py`)**: Computes account 1h and 24h median baselines, dashboard totals (exact sum of post rows), engagement rate, and watch-through percentage.
- **Server & 5-Screen Mobile-First UI (`server.py`, `static/index.html`, `static/app.js`)**:
  1. **Caption Studio**: Video upload / transcript input, platform toggles, 3 caption variants with hook, body, CTA, hashtags, and source transcript line.
  2. **Publish Sheet**: Platform checklist, per-platform caption editor, Publish Now / Schedule, and live status transitions (`queued → uploading → processing → published`).
  3. **Live Pulse**: Auto-refreshes every 4 seconds against the account's 1h median baseline.
  4. **Dashboard**: Totals, 10-post SVG trend chart, sortable post table, and post detail with metric timeline and retention curve.
  5. **Coach**: Ranked, evidence-backed suggestions with "Create the follow-up" handoff to Caption Studio.

## What Passes
- `seed.py` ran cleanly and verified 25 posts, 380 metric snapshots, and 25 recommendations in `loop.db`.
- `server.py` started and is listening on `http://127.0.0.1:3000`.

## What Was Skipped & Why
- **Next.js / Prisma**: Node.js (`node`/`npm`/`npx`) is not installed on this machine, so the app was built with Python 3.9.6 (`ThreadingHTTPServer` + `sqlite3`) and Tailwind CSS.
- **Browser Verification (A–E)**: The `chrome_devtools` MCP server is not available in this session, and sandboxed `urllib.request` to `127.0.0.1:3000` is blocked by sandbox network rules. You can open `http://127.0.0.1:3000` directly in your browser to run through the 3-minute demo script in `README.md`.
