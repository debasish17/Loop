import os
import sqlite3
from pathlib import Path

DB_PATH = os.environ.get("DATABASE_PATH", str(Path(__file__).parent / "loop.db"))


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS workspace (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS user (
            id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            email TEXT NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY (workspace_id) REFERENCES workspace(id)
        );

        CREATE TABLE IF NOT EXISTS social_account (
            id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            handle TEXT NOT NULL,
            connected INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (workspace_id) REFERENCES workspace(id)
        );

        CREATE TABLE IF NOT EXISTS post (
            id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            title TEXT NOT NULL,
            video_url TEXT NOT NULL,
            duration_sec INTEGER NOT NULL,
            aspect_ratio TEXT NOT NULL,
            hook_score REAL NOT NULL DEFAULT 0.7,
            published_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'published',
            FOREIGN KEY (workspace_id) REFERENCES workspace(id)
        );

        CREATE TABLE IF NOT EXISTS post_variant (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            caption TEXT NOT NULL,
            hashtags TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'queued',
            status_reason TEXT NOT NULL DEFAULT '',
            platform_post_id TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (post_id) REFERENCES post(id)
        );

        CREATE TABLE IF NOT EXISTS publish_job (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            scheduled_for TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (post_id) REFERENCES post(id)
        );

        CREATE TABLE IF NOT EXISTS metric_snapshot (
            id TEXT PRIMARY KEY,
            post_variant_id TEXT NOT NULL,
            captured_at TEXT NOT NULL,
            minutes_since_publish INTEGER NOT NULL,
            views INTEGER NOT NULL,
            likes INTEGER NOT NULL,
            comments INTEGER NOT NULL,
            saves INTEGER NOT NULL,
            shares INTEGER NOT NULL,
            watch_time_sec REAL NOT NULL,
            followers_gained INTEGER NOT NULL,
            FOREIGN KEY (post_variant_id) REFERENCES post_variant(id)
        );

        CREATE TABLE IF NOT EXISTS transcript (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            lines_json TEXT NOT NULL,
            FOREIGN KEY (post_id) REFERENCES post(id)
        );

        CREATE TABLE IF NOT EXISTS caption_variant (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            hook TEXT NOT NULL,
            body TEXT NOT NULL,
            cta TEXT NOT NULL,
            hashtags_json TEXT NOT NULL,
            source_line TEXT NOT NULL,
            FOREIGN KEY (post_id) REFERENCES post(id)
        );

        CREATE TABLE IF NOT EXISTS insight (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            signal TEXT NOT NULL,
            value REAL NOT NULL,
            baseline_value REAL NOT NULL,
            direction TEXT NOT NULL,
            evidence TEXT NOT NULL,
            FOREIGN KEY (post_id) REFERENCES post(id)
        );

        CREATE TABLE IF NOT EXISTS recommendation (
            id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            text TEXT NOT NULL,
            evidence TEXT NOT NULL,
            impact TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            follow_up_brief TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (post_id) REFERENCES post(id)
        );
        """
    )
    conn.commit()
    conn.close()
