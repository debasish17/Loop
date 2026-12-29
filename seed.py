import json
import random
from datetime import datetime, timedelta, timezone
from db import get_conn, init_db

PLATFORMS = ["instagram", "youtube", "tiktok", "linkedin"]
SNAPSHOT_MINUTES = [1, 10, 60, 360, 1440]

TOPICS = [
    ("3-second hook formula that doubled my retention", 38, "9:16", 0.92),
    ("Why I stopped editing with jump cuts", 45, "9:16", 0.68),
    ("My exact Notion content calendar setup", 52, "9:16", 0.74),
    ("Stop using generic CTAs in your reels", 29, "9:16", 0.88),
    ("How I batch 12 shorts in 90 minutes", 58, "9:16", 0.79),
    ("The lighting mistake killing your watch time", 34, "9:16", 0.94),
    ("Testing 3 different mic placements", 41, "9:16", 0.65),
    ("Why your first frame needs movement", 27, "9:16", 0.81),
    ("Breaking down my highest-saving carousel", 49, "9:16", 0.72),
    ("10 minutes to fix your audio levels", 36, "9:16", 0.69),
    ("What 30 days of daily posting taught me", 55, "9:16", 0.76),
    ("The B-roll trick nobody talks about", 31, "9:16", 0.83),
    ("Why I switched from CapCut to DaVinci", 47, "9:16", 0.62),
    ("How to write captions that actually convert", 39, "9:16", 0.77),
    ("My $0 desk setup for crisp talking-head video", 44, "9:16", 0.71),
    ("Stop burying the payoff at the end", 26, "9:16", 0.85),
    ("How I repurpose 1 YouTube video into 5 clips", 53, "9:16", 0.73),
    ("The retention cliff at second 4 explained", 35, "9:16", 0.80),
    ("Why posting at 8am beat 6pm for my account", 32, "9:16", 0.78),
    ("3 hooks I stole from top tech creators", 42, "9:16", 0.75),
    ("Behind the scenes of a 100k-view short", 48, "9:16", 0.91),
    ("Why my worst-performing video had 0 saves", 33, "9:16", 0.42),
    ("Testing silent vs narrated tutorials", 40, "9:16", 0.45),
    ("Unpopular opinion on trending audio", 28, "9:16", 0.48),
    ("How I track my first-hour velocity", 37, "9:16", 0.76),
]


def seed_if_empty() -> None:
    init_db()
    conn = get_conn()
    cur = conn.cursor()
    count = cur.execute("SELECT COUNT(*) FROM post").fetchone()[0]
    if count > 0:
        conn.close()
        return

    rng = random.Random(42)
    now = datetime.now(timezone.utc)
    ws_id = "ws_default"
    user_id = "user_default"

    cur.execute(
        "INSERT INTO workspace (id, name, created_at) VALUES (?, ?, ?)",
        (ws_id, "Creator Studio", now.isoformat()),
    )
    cur.execute(
        "INSERT INTO user (id, workspace_id, email, name) VALUES (?, ?, ?, ?)",
        (user_id, ws_id, "alex@loop.studio", "Alex Rivera"),
    )

    handles = {
        "instagram": "@alexcreates",
        "youtube": "@AlexCreatesYT",
        "tiktok": "@alexcreates.tok",
        "linkedin": "Alex Rivera",
    }
    for p in PLATFORMS:
        cur.execute(
            "INSERT INTO social_account (id, workspace_id, platform, handle, connected) VALUES (?, ?, ?, ?, ?)",
            (f"acc_{p}", ws_id, p, handles[p], 1),
        )

    # Indices 0 and 5 are viral; 21, 22, 23 are flopped
    viral_indices = {0, 5}
    flop_indices = {21, 22, 23}

    # Curve weights at 1m, 10m, 60m, 360m, 1440m
    curve_weights = {1: 0.03, 10: 0.16, 60: 0.45, 360: 0.78, 1440: 1.0}

    for idx, (title, duration_sec, aspect_ratio, hook_score) in enumerate(TOPICS):
        post_id = f"post_{idx + 1:02d}"
        days_ago = 30 - int((idx / 25) * 29)
        pub_dt = now - timedelta(days=days_ago, hours=rng.randint(1, 10))
        cur.execute(
            """
            INSERT INTO post (id, workspace_id, title, video_url, duration_sec, aspect_ratio, hook_score, published_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                post_id,
                ws_id,
                title,
                f"/mock-videos/{post_id}.mp4",
                duration_sec,
                aspect_ratio,
                hook_score,
                pub_dt.isoformat(),
                "published",
            ),
        )

        # Transcript
        lines = [
            f"Most creators miss this in the first 3 seconds of {title.lower()}.",
            "Here is the exact breakdown from my own analytics this month.",
            "Try this one change on your next upload and watch the 1-hour curve.",
        ]
        cur.execute(
            "INSERT INTO transcript (id, post_id, raw_text, lines_json) VALUES (?, ?, ?, ?)",
            (f"tr_{post_id}", post_id, " ".join(lines), json.dumps(lines)),
        )

        # Assign 2-4 platforms per post so all 4 platforms are well-represented
        num_platforms = 4 if idx % 3 == 0 else (3 if idx % 2 == 0 else 2)
        chosen_platforms = PLATFORMS[:num_platforms] if idx % 2 == 0 else PLATFORMS[-num_platforms:]

        if idx in viral_indices:
            base_24h_views = rng.randint(8800, 14200)
            eng_mult = 0.085
            watch_ratio = 0.76
        elif idx in flop_indices:
            base_24h_views = rng.randint(130, 240)
            eng_mult = 0.021
            watch_ratio = 0.28
        else:
            base_24h_views = rng.randint(900, 2100)
            eng_mult = 0.048
            watch_ratio = 0.54

        total_post_views_24h = 0
        total_post_saves_24h = 0

        for p_idx, platform in enumerate(chosen_platforms):
            pv_id = f"pv_{post_id}_{platform}"
            cur.execute(
                """
                INSERT INTO post_variant (id, post_id, platform, caption, hashtags, status, status_reason, platform_post_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pv_id,
                    post_id,
                    platform,
                    f"{title} — here is what actually moved the needle.",
                    json.dumps(["#creator", "#videotips", f"#{platform}"]),
                    "published",
                    "Published successfully",
                    f"{platform}_{post_id}",
                ),
            )

            plat_factor = {"tiktok": 1.25, "instagram": 1.0, "youtube": 0.9, "linkedin": 0.55}[platform]
            target_24h = int(base_24h_views * plat_factor * rng.uniform(0.88, 1.12))
            total_post_views_24h += target_24h

            for m in SNAPSHOT_MINUTES:
                w = curve_weights[m]
                views = max(5, int(target_24h * w))
                likes = max(1, int(views * eng_mult * 0.65))
                comments = max(0, int(views * eng_mult * 0.12))
                saves = max(0, int(views * eng_mult * 0.15))
                shares = max(0, int(views * eng_mult * 0.08))
                if m == 1440:
                    total_post_saves_24h += saves
                watch_time_sec = round(views * duration_sec * watch_ratio, 1)
                followers_gained = max(0, int(views * (0.006 if idx in viral_indices else 0.002)))
                snap_dt = pub_dt + timedelta(minutes=m)
                cur.execute(
                    """
                    INSERT INTO metric_snapshot (
                        id, post_variant_id, captured_at, minutes_since_publish,
                        views, likes, comments, saves, shares, watch_time_sec, followers_gained
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"ms_{pv_id}_{m}",
                        pv_id,
                        snap_dt.isoformat(),
                        m,
                        views,
                        likes,
                        comments,
                        saves,
                        shares,
                        watch_time_sec,
                        followers_gained,
                    ),
                )

        # Seed insight and recommendation citing exact numbers
        if idx in viral_indices:
            rec_text = f"Repeat this {duration_sec}s hook structure with a visual pattern interrupt in the first 3 seconds."
            evidence = f"Hit {total_post_views_24h} views and {total_post_saves_24h} saves in 24h (vs 1450 median views across 25 posts)."
            impact = "high"
        elif idx in flop_indices:
            rec_text = "Shorten the opening setup to under 3 seconds and add an on-screen question."
            evidence = f"Dropped to {total_post_views_24h} views in 24h with {int(watch_ratio * 100)}% watch-through (vs 54% account median)."
            impact = "high"
        else:
            rec_text = "Test a stronger save-worthy checklist CTA in the final 5 seconds."
            evidence = f"Reached {total_post_views_24h} views and {total_post_saves_24h} saves in 24h across {len(chosen_platforms)} platforms."
            impact = "medium"

        cur.execute(
            """
            INSERT INTO insight (id, post_id, signal, value, baseline_value, direction, evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"ins_{post_id}",
                post_id,
                "24h_views",
                float(total_post_views_24h),
                1450.0,
                "up" if total_post_views_24h >= 1450 else "down",
                evidence,
            ),
        )
        cur.execute(
            """
            INSERT INTO recommendation (id, post_id, text, evidence, impact, status, follow_up_brief)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"rec_{post_id}",
                post_id,
                rec_text,
                evidence,
                impact,
                "pending",
                f"Follow-up to '{title}': {rec_text} Based on: {evidence}",
            ),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    seed_if_empty()
    print("Seeded Loop database successfully.")
