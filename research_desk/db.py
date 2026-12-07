"""SQLite storage.

Every fetch attempt is recorded, including failures. That gives us an audit
trail: what we read, from where, when, and what went wrong.
"""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    url           TEXT NOT NULL,      -- the URL we were asked to fetch
    final_url     TEXT,               -- the URL after redirects
    domain        TEXT,
    fetched_at    TEXT NOT NULL,      -- UTC time of our fetch (ISO 8601)
    status        TEXT NOT NULL,      -- ok | http_error | blocked_by_robots | unsupported_type
                                      -- | too_large | too_short | network_error
    http_status   INTEGER,
    content_type  TEXT,
    title         TEXT,
    site_name     TEXT,
    meta_date     TEXT,               -- date found in page metadata; NOT independently checked
    text          TEXT,               -- main article text extracted from the page
    text_sha256   TEXT,               -- fingerprint of the text, to detect changes later
    error         TEXT
);
CREATE INDEX IF NOT EXISTS idx_snapshots_url ON snapshots(url);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row  # Lets us read columns by name.
    conn.executescript(SCHEMA)
    return conn


def save_snapshot(conn: sqlite3.Connection, record: dict) -> int:
    columns = ", ".join(record.keys())
    placeholders = ", ".join("?" for _ in record)
    cur = conn.execute(
        f"INSERT INTO snapshots ({columns}) VALUES ({placeholders})",
        list(record.values()),
    )
    conn.commit()
    return cur.lastrowid


def latest_snapshot(conn: sqlite3.Connection, url: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM snapshots WHERE url = ? ORDER BY id DESC LIMIT 1", (url,)
    ).fetchone()
