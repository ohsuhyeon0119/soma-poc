import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "sessions.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    filename TEXT,
    statements INTEGER,
    last_event_name TEXT,
    uploaded_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
"""


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def create_session(name: str) -> str:
    session_id = uuid.uuid4().hex
    with _connect() as conn:
        conn.execute(
            "INSERT INTO sessions (id, name, created_at) VALUES (?, ?, ?)",
            (session_id, name, datetime.now(timezone.utc).isoformat()),
        )
    return session_id


def list_sessions() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.name, s.created_at,
                   COUNT(e.id) AS episode_count,
                   MAX(e.uploaded_at) AS last_uploaded_at
            FROM sessions s
            LEFT JOIN episodes e ON e.session_id = s.id
            GROUP BY s.id
            ORDER BY s.created_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_session(session_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return dict(row) if row else None


def list_episodes(session_id: str) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM episodes WHERE session_id = ? ORDER BY seq ASC",
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def add_episode(session_id: str, filename: str, statements: int, last_event_name: str | None):
    with _connect() as conn:
        next_seq = conn.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM episodes WHERE session_id = ?",
            (session_id,),
        ).fetchone()[0]
        conn.execute(
            """
            INSERT INTO episodes (session_id, seq, filename, statements, last_event_name, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, next_seq, filename, statements, last_event_name, datetime.now(timezone.utc).isoformat()),
        )


def clear_episodes(session_id: str):
    with _connect() as conn:
        conn.execute("DELETE FROM episodes WHERE session_id = ?", (session_id,))


def delete_session(session_id: str):
    with _connect() as conn:
        conn.execute("DELETE FROM episodes WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
