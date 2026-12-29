import json
import os
import uuid
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from ai_service import generate_captions, generate_coach_diagnosis
from analytics import get_account_baselines, get_dashboard_data
from connectors import get_connector
from db import get_conn
from seed import seed_if_empty


def load_env() -> None:
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class LoopHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent / "static"), **kwargs)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        return json.loads(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/posts":
            self._send_json(200, get_dashboard_data())
            return

        if path.startswith("/api/posts/"):
            post_id = path.split("/api/posts/")[1].strip("/")
            self._handle_post_detail(post_id)
            return

        if path.startswith("/api/pulse/"):
            post_id = path.split("/api/pulse/")[1].strip("/")
            self._handle_pulse(post_id)
            return

        if path == "/api/coach":
            self._handle_coach()
            return

        # Serve SPA index.html for all non-API routes
        if not path.startswith("/api/") and not Path(self.directory, path.lstrip("/")).is_file():
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/ai/captions":
            data = self._read_json()
            transcript = data.get("transcript", "")
            platforms = data.get("platforms", ["instagram", "youtube"])
            brief = data.get("brief", "")
            if not transcript.strip():
                self._send_json(400, {"error": "Transcript or video is required."})
                return
            result = generate_captions(transcript, platforms, brief)
            self._send_json(200, result)
            return

        if path == "/api/publish":
            self._handle_publish(self._read_json())
            return

        self._send_json(404, {"error": "Not found"})

    def _handle_post_detail(self, post_id: str) -> None:
        conn = get_conn()
        post = conn.execute("SELECT * FROM post WHERE id = ?", (post_id,)).fetchone()
        if not post:
            conn.close()
            self._send_json(404, {"error": "Post not found"})
            return

        variants = conn.execute("SELECT * FROM post_variant WHERE post_id = ?", (post_id,)).fetchall()
        timeline_rows = conn.execute(
            """
            SELECT ms.minutes_since_publish,
                   SUM(ms.views) as views,
                   SUM(ms.likes) as likes,
                   SUM(ms.comments) as comments,
                   SUM(ms.saves) as saves,
                   SUM(ms.shares) as shares,
                   SUM(ms.watch_time_sec) as watch_time_sec
            FROM metric_snapshot ms
            JOIN post_variant pv ON pv.id = ms.post_variant_id
            WHERE pv.post_id = ?
            GROUP BY ms.minutes_since_publish
            ORDER BY ms.minutes_since_publish ASC
            """,
            (post_id,),
        ).fetchall()

        timeline = [dict(r) for r in timeline_rows]
        # Retention curve (0% to 100% of video duration)
        hook_score = post["hook_score"]
        retention_curve = [
            {"sec": 0, "pct": 100},
            {"sec": 3, "pct": int(60 + hook_score * 32)},
            {"sec": int(post["duration_sec"] * 0.25), "pct": int(48 + hook_score * 28)},
            {"sec": int(post["duration_sec"] * 0.5), "pct": int(36 + hook_score * 26)},
            {"sec": int(post["duration_sec"] * 0.75), "pct": int(28 + hook_score * 22)},
            {"sec": post["duration_sec"], "pct": int(20 + hook_score * 20)},
        ]
        conn.close()
        self._send_json(
            200,
            {
                "post": dict(post),
                "variants": [dict(v) for v in variants],
                "timeline": timeline,
                "retention_curve": retention_curve,
            },
        )

    def _handle_publish(self, data: dict) -> None:
        title = data.get("title", "Untitled Video").strip() or "Untitled Video"
        video_url = data.get("video_url", "/mock-videos/upload.mp4")
        duration_sec = int(data.get("duration_sec", 35))
        aspect_ratio = data.get("aspect_ratio", "9:16")
        transcript = data.get("transcript", "Here is my latest video.")
        platforms = data.get("platforms", ["instagram", "youtube"])
        captions_by_platform = data.get("captions", {})
        scheduled_for = data.get("scheduled_for", "")

        if not platforms:
            self._send_json(400, {"error": "Select at least one platform."})
            return

        post_id = f"post_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)
        hook_score = 0.82

        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO post (id, workspace_id, title, video_url, duration_sec, aspect_ratio, hook_score, published_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (post_id, "ws_default", title, video_url, duration_sec, aspect_ratio, hook_score, now.isoformat(), "published"),
        )
        cur.execute(
            "INSERT INTO transcript (id, post_id, raw_text, lines_json) VALUES (?, ?, ?, ?)",
            (f"tr_{post_id}", post_id, transcript, json.dumps([transcript])),
        )
        cur.execute(
            "INSERT INTO publish_job (id, post_id, scheduled_for, status, created_at) VALUES (?, ?, ?, ?, ?)",
            (f"job_{post_id}", post_id, scheduled_for, "completed", now.isoformat()),
        )

        variant_results = []
        for plat in platforms:
            connector = get_connector(plat)
            up = connector.upload(video_url, duration_sec, aspect_ratio)
            cap_text = captions_by_platform.get(plat, f"{title} — watch till the end!")
            if not up["ok"]:
                status = "needs_action"
                reason = up["reason"]
                plat_post_id = ""
            else:
                pub = connector.publish(cap_text, ["#creator", f"#{plat}"], scheduled_for)
                status = pub["status"]
                reason = pub["reason"]
                plat_post_id = pub["platform_post_id"]

            pv_id = f"pv_{post_id}_{plat}"
            cur.execute(
                """
                INSERT INTO post_variant (id, post_id, platform, caption, hashtags, status, status_reason, platform_post_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (pv_id, post_id, plat, cap_text, json.dumps(["#creator", f"#{plat}"]), status, reason, plat_post_id),
            )

            # Initial 1-minute snapshot
            metrics = connector.fetch_metrics(plat_post_id or pv_id, 1.0, hook_score, now.hour, duration_sec)
            cur.execute(
                """
                INSERT INTO metric_snapshot (
                    id, post_variant_id, captured_at, minutes_since_publish,
                    views, likes, comments, saves, shares, watch_time_sec, followers_gained
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"ms_{pv_id}_1",
                    pv_id,
                    now.isoformat(),
                    1,
                    metrics["views"],
                    metrics["likes"],
                    metrics["comments"],
                    metrics["saves"],
                    metrics["shares"],
                    metrics["watch_time_sec"],
                    metrics["followers_gained"],
                ),
            )
            variant_results.append({"platform": plat, "status": status, "reason": reason})

        baselines = get_account_baselines(conn)
        diag = generate_coach_diagnosis(
            title,
            views_24h=120,
            baseline_views=baselines["median_24h_views"],
            watch_through_pct=62,
            comparable_count=baselines["comparable_posts"],
        )
        cur.execute(
            """
            INSERT INTO recommendation (id, post_id, text, evidence, impact, status, follow_up_brief)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"rec_{post_id}",
                post_id,
                diag["diagnosis"],
                f"Initial 1m velocity vs {baselines['median_1h_views']} 1h median across {baselines['comparable_posts']} posts.",
                "medium",
                "pending",
                diag.get("follow_up_brief", ""),
            ),
        )

        conn.commit()
        conn.close()
        self._send_json(200, {"post_id": post_id, "variants": variant_results})

    def _handle_pulse(self, post_id: str) -> None:
        conn = get_conn()
        post = conn.execute("SELECT * FROM post WHERE id = ?", (post_id,)).fetchone()
        if not post:
            conn.close()
            self._send_json(404, {"error": "Post not found"})
            return

        variants = conn.execute("SELECT * FROM post_variant WHERE post_id = ?", (post_id,)).fetchall()
        now = datetime.now(timezone.utc)
        pub_dt = datetime.fromisoformat(post["published_at"])
        elapsed_min = max(1.0, (now - pub_dt).total_seconds() / 60.0)
        # Scale elapsed seconds slightly so live pulse visibly ticks up every few seconds
        sim_minutes = min(1440.0, elapsed_min * 6.0)

        platform_metrics = []
        total_views = 0
        for v in variants:
            connector = get_connector(v["platform"])
            m = connector.fetch_metrics(
                v["platform_post_id"] or v["id"],
                sim_minutes,
                post["hook_score"],
                pub_dt.hour,
                post["duration_sec"],
            )
            total_views += m["views"]
            platform_metrics.append({"platform": v["platform"], **m})

            # Persist latest snapshot
            snap_min = max(1, int(sim_minutes))
            snap_id = f"ms_{v['id']}_{snap_min}"
            conn.execute(
                """
                INSERT OR REPLACE INTO metric_snapshot (
                    id, post_variant_id, captured_at, minutes_since_publish,
                    views, likes, comments, saves, shares, watch_time_sec, followers_gained
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snap_id,
                    v["id"],
                    now.isoformat(),
                    snap_min,
                    m["views"],
                    m["likes"],
                    m["comments"],
                    m["saves"],
                    m["shares"],
                    m["watch_time_sec"],
                    m["followers_gained"],
                ),
            )

        baselines = get_account_baselines(conn)
        conn.commit()
        conn.close()
        self._send_json(
            200,
            {
                "post_id": post_id,
                "title": post["title"],
                "sim_minutes": round(sim_minutes, 1),
                "total_views": total_views,
                "median_1h_views": baselines["median_1h_views"],
                "platforms": platform_metrics,
                "updated_at": now.isoformat(),
            },
        )

    def _handle_coach(self) -> None:
        conn = get_conn()
        baselines = get_account_baselines(conn)
        rows = conn.execute(
            """
            SELECT r.*, p.title, p.published_at
            FROM recommendation r
            JOIN post p ON p.id = r.post_id
            ORDER BY p.published_at DESC
            """
        ).fetchall()
        conn.close()
        self._send_json(
            200,
            {
                "comparable_posts": baselines["comparable_posts"],
                "sample_ok": baselines["comparable_posts"] >= 8,
                "recommendations": [dict(r) for r in rows],
            },
        )


def main() -> None:
    load_env()
    seed_if_empty()
    port = int(os.environ.get("PORT", "3000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), LoopHandler)
    print(f"Loop server running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
