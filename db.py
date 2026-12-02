"""SQL data layer (sample project).

Schema (relationships):
    users 1--* conversations 1--* messages
    conversations 1--1 feedback

SQLite is used for the demo so it runs with no setup. PostgreSQL is a
one-line change: set DATABASE_URL to a postgres DSN and use psycopg —
the SQL below is standard SQL and works on both (the `?` placeholders
in the queries are SQLite-style; the FastAPI version uses named params).
"""
import os
import sqlite3

DATABASE_URL = os.getenv("DATABASE_URL", "")  # e.g. postgresql://user:pass@host/db
DB_PATH = os.getenv(
    "DASHBOARD_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.db"),
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    escalated INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    response_ms INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL UNIQUE REFERENCES conversations(id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT
);
-- Indexes: the dashboard's aggregation queries filter/join on these.
CREATE INDEX IF NOT EXISTS idx_conv_user ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_msg_role ON messages(role);
"""


def connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def get_stats(conn: sqlite3.Connection) -> dict:
    """Dashboard aggregates — one query per metric, all indexed."""
    row = conn.execute("""
        SELECT
            (SELECT COUNT(*) FROM conversations) AS total_conversations,
            (SELECT COUNT(*) FROM messages WHERE role = 'assistant') AS total_answers,
            (SELECT COUNT(*) FROM conversations WHERE escalated = 1) AS escalated,
            (SELECT ROUND(AVG(response_ms), 1) FROM messages
              WHERE role = 'assistant' AND response_ms IS NOT NULL) AS avg_response_ms,
            (SELECT ROUND(AVG(rating), 2) FROM feedback) AS avg_rating
    """).fetchone()
    return dict(row)


def get_conversations(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    """Conversations with their user and message count (JOIN + GROUP BY)."""
    rows = conn.execute("""
        SELECT c.id, c.title, c.escalated, c.created_at,
               u.name AS user_name,
               COUNT(m.id) AS message_count,
               f.rating AS rating
        FROM conversations c
        JOIN users u ON u.id = c.user_id
        LEFT JOIN messages m ON m.conversation_id = c.id
        LEFT JOIN feedback f ON f.conversation_id = c.id
        GROUP BY c.id
        ORDER BY c.created_at DESC
        LIMIT ?
    """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_daily_usage(conn: sqlite3.Connection) -> list[dict]:
    """Messages per day — the usage chart data."""
    rows = conn.execute("""
        SELECT substr(created_at, 1, 10) AS day,
               COUNT(*) AS messages,
               SUM(CASE WHEN role = 'assistant' THEN 1 ELSE 0 END) AS answers
        FROM messages
        GROUP BY day
        ORDER BY day
    """).fetchall()
    return [dict(r) for r in rows]
