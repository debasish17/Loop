# Loop — Social-Media Toolbox

Loop takes one video through one loop: write the caption, publish it to Instagram, YouTube, TikTok, and LinkedIn, watch the first hour of performance live, and get a ranked, evidence-backed suggestion for the next post.

## How to Run
```bash
python3 server.py
```
Then open [http://127.0.0.1:3000](http://127.0.0.1:3000) in your browser.
On first run, `seed.py` automatically creates `loop.db` (SQLite) and seeds 25 posts across 4 platforms over 30 days (including 2 viral posts and 3 flopped posts) with snapshots at 1m, 10m, 1h, 6h, and 24h.

## Environment Variables (`.env`)
See `.env.example`:
- `GEMINI_API_KEY`: Optional. If set, server-side calls use `gemini-2.5-flash` with strict JSON schema + 1 retry + number-grounding validation. If missing, Loop falls back to a deterministic template generator so the app still runs.
- `PORT`: Server port (default `3000`).
- `DATABASE_PATH`: SQLite database path (default `loop.db`).

## Three-Minute Demo Script
1. **Caption Studio (0:00–0:45)**: Upload a video or use the pre-filled transcript, select Instagram + YouTube, and click **Generate 3 Captions**. Point out the hook, body, CTA, hashtags, and the exact transcript line each hook came from.
2. **Publish Sheet (0:45–1:20)**: Click **Use in Publish**, review the per-platform checklist, and click **Publish Now**. Watch both rows transition `queued → uploading → processing → published`.
3. **Live Pulse (1:20–2:00)**: Switch to **Pulse** to watch views, watch time, likes, comments, saves, shares, and follows update every 4 seconds against the account's own 1-hour median baseline.
4. **Dashboard (2:00–2:30)**: Switch to **Dashboard** to see totals, the 10-post trend chart, sortable post table, and click any post to inspect its metric timeline and retention curve.
5. **Coach (2:30–3:00)**: Switch to **Coach** to view ranked, evidence-backed suggestions citing exact numbers from the creator's data, and click **Create the follow-up** to jump back into Caption Studio pre-filled with the brief.

## Simulated vs. Real
- **Simulated**: Social platform OAuth, video upload, publishing, and live metric curves are implemented via `MockPlatformConnector` in `connectors.py` behind the `PlatformConnector` interface. Every screen displays a **Simulated data** badge.
- **Real**: SQLite persistence (`loop.db`), server-side Gemini API integration (when `GEMINI_API_KEY` is provided), baseline median calculations, and the 8-post sample-size guard are all real.
