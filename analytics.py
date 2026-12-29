import statistics
from typing import Dict, Any, List
from db import get_conn


def get_account_baselines(conn) -> Dict[str, Any]:
    rows_1h = conn.execute(
        """
        SELECT pv.post_id, SUM(ms.views) as views_1h
        FROM metric_snapshot ms
        JOIN post_variant pv ON pv.id = ms.post_variant_id
        WHERE ms.minutes_since_publish = 60
        GROUP BY pv.post_id
        """
    ).fetchall()
    views_1h_list = [r["views_1h"] for r in rows_1h]
    median_1h = int(statistics.median(views_1h_list)) if views_1h_list else 640

    rows_24h = conn.execute(
        """
        SELECT pv.post_id, SUM(ms.views) as views_24h
        FROM metric_snapshot ms
        JOIN post_variant pv ON pv.id = ms.post_variant_id
        WHERE ms.minutes_since_publish = 1440
        GROUP BY pv.post_id
        """
    ).fetchall()
    views_24h_list = [r["views_24h"] for r in rows_24h]
    median_24h = int(statistics.median(views_24h_list)) if views_24h_list else 1450

    return {
        "median_1h_views": median_1h,
        "median_24h_views": median_24h,
        "comparable_posts": len(views_24h_list),
    }


def get_dashboard_data() -> Dict[str, Any]:
    conn = get_conn()
    posts = conn.execute("SELECT * FROM post ORDER BY published_at DESC").fetchall()
    post_rows: List[Dict[str, Any]] = []

    total_views = 0
    total_likes = 0
    total_comments = 0
    total_saves = 0
    total_shares = 0

    for p in posts:
        # Get latest snapshot per variant for this post
        snaps = conn.execute(
            """
            SELECT ms.*
            FROM metric_snapshot ms
            JOIN post_variant pv ON pv.id = ms.post_variant_id
            WHERE pv.post_id = ?
              AND ms.minutes_since_publish = (
                  SELECT MAX(ms2.minutes_since_publish)
                  FROM metric_snapshot ms2
                  WHERE ms2.post_variant_id = ms.post_variant_id
              )
            """,
            (p["id"],),
        ).fetchall()

        views = sum(s["views"] for s in snaps)
        likes = sum(s["likes"] for s in snaps)
        comments = sum(s["comments"] for s in snaps)
        saves = sum(s["saves"] for s in snaps)
        shares = sum(s["shares"] for s in snaps)
        watch_time = sum(s["watch_time_sec"] for s in snaps)

        eng_rate = round(((likes + comments + saves + shares) / views) * 100, 1) if views > 0 else 0.0
        watch_through = (
            round(min(100.0, (watch_time / (views * max(1, p["duration_sec"]))) * 100), 1)
            if views > 0
            else 0.0
        )

        total_views += views
        total_likes += likes
        total_comments += comments
        total_saves += saves
        total_shares += shares

        platforms = [
            r["platform"]
            for r in conn.execute("SELECT platform FROM post_variant WHERE post_id = ?", (p["id"],)).fetchall()
        ]

        post_rows.append(
            {
                "id": p["id"],
                "title": p["title"],
                "published_at": p["published_at"],
                "duration_sec": p["duration_sec"],
                "platforms": platforms,
                "views": views,
                "likes": likes,
                "comments": comments,
                "saves": saves,
                "shares": shares,
                "engagement_rate": eng_rate,
                "watch_through": watch_through,
            }
        )

    baselines = get_account_baselines(conn)
    conn.close()

    return {
        "totals": {
            "views": total_views,
            "likes": total_likes,
            "comments": total_comments,
            "saves": total_saves,
            "shares": total_shares,
            "posts_count": len(post_rows),
        },
        "baselines": baselines,
        "posts": post_rows,
    }
