from __future__ import annotations
import sqlite3
import json
import os
from pathlib import Path
from datetime import datetime, timezone


class SQLiteSessionStore:
    def __init__(self, db_path: str = "data/sessions.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    archived INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    run_id TEXT,
                    question TEXT,
                    answer TEXT,
                    mode TEXT,
                    sql TEXT,
                    rows TEXT,
                    platform TEXT,
                    created_at TEXT
                )
            """)
            conn.commit()

    def ensure_session(self, session_id: str, user_id: str = ""):
        with self._conn() as conn:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT OR IGNORE INTO sessions (session_id, user_id, created_at, updated_at) VALUES (?,?,?,?)",
                (session_id, user_id, now, now)
            )
            conn.commit()

    def append_turn(self, session_id: str, run_id: str, question: str, answer: str,
                    mode: str = "", sql: str = "", rows: list = None, platform: dict = None):
        self.ensure_session(session_id)
        with self._conn() as conn:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO turns (session_id, run_id, question, answer, mode, sql, rows, platform, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (session_id, run_id, question, answer, mode, sql,
                 json.dumps(rows or []), json.dumps(platform or {}), now)
            )
            conn.execute("UPDATE sessions SET updated_at=? WHERE session_id=?", (now, session_id))
            conn.commit()

    def get_history(self, session_id: str, limit: int = 5) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT question, answer, mode FROM turns WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, limit)
            ).fetchall()
        return [{"question": r[0], "answer": r[1], "mode": r[2]} for r in reversed(rows)]

    def get_transcript(self, session_id: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT run_id, question, answer, mode, sql, rows, platform, created_at "
                "FROM turns WHERE session_id=? ORDER BY id",
                (session_id,)
            ).fetchall()
        return [{"run_id": r[0], "question": r[1], "answer": r[2], "mode": r[3],
                 "sql": r[4], "rows": json.loads(r[5] or "[]"),
                 "platform": json.loads(r[6] or "{}"), "created_at": r[7]} for r in rows]

    def list_sessions(self, user_id: str = "") -> list[dict]:
        with self._conn() as conn:
            if user_id:
                rows = conn.execute(
                    "SELECT session_id, user_id, created_at, updated_at FROM sessions "
                    "WHERE user_id=? AND archived=0 ORDER BY updated_at DESC", (user_id,)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT session_id, user_id, created_at, updated_at FROM sessions "
                    "WHERE archived=0 ORDER BY updated_at DESC"
                ).fetchall()
        return [{"session_id": r[0], "user_id": r[1], "created_at": r[2], "updated_at": r[3]} for r in rows]

    def archive_session(self, session_id: str):
        with self._conn() as conn:
            conn.execute("UPDATE sessions SET archived=1 WHERE session_id=?", (session_id,))
            conn.commit()

    def delete_session(self, session_id: str):
        with self._conn() as conn:
            conn.execute("DELETE FROM turns WHERE session_id=?", (session_id,))
            conn.execute("DELETE FROM sessions WHERE session_id=?", (session_id,))
            conn.commit()

    def get_run(self, run_id: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT run_id, question, answer, mode, sql, rows, platform, created_at "
                "FROM turns WHERE run_id=?", (run_id,)
            ).fetchone()
        if not row:
            return None
        return {"run_id": row[0], "question": row[1], "answer": row[2], "mode": row[3],
                "sql": row[4], "rows": json.loads(row[5] or "[]"),
                "platform": json.loads(row[6] or "{}"), "created_at": row[7]}
