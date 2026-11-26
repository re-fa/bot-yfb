"""SQLite storage: users, interaction log and the Telegram file_id cache."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path


class Store:
    def __init__(self, path: Path):
        self.path = path
        with closing(self._conn()) as conn, conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users(
                    id INTEGER PRIMARY KEY,
                    username TEXT NOT NULL DEFAULT '',
                    first_name TEXT NOT NULL DEFAULT '',
                    joined TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    interactions INTEGER NOT NULL DEFAULT 0,
                    blocked INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS interactions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    at TEXT NOT NULL,
                    kind TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_interactions_at ON interactions(at);
                CREATE TABLE IF NOT EXISTS file_cache(
                    key TEXT PRIMARY KEY,
                    size INTEGER NOT NULL,
                    tag INTEGER NOT NULL,
                    file_id TEXT NOT NULL
                );
                """
            )

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    # users and interactions

    def register(self, user, kind: str) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with closing(self._conn()) as conn, conn:
            conn.execute(
                """
                INSERT INTO users(id, username, first_name, joined, last_seen, interactions, blocked)
                VALUES(?,?,?,?,?,1,0)
                ON CONFLICT(id) DO UPDATE SET
                    username=excluded.username,
                    first_name=excluded.first_name,
                    last_seen=excluded.last_seen,
                    interactions=interactions+1,
                    blocked=0
                """,
                (user.id, user.username or "", user.first_name or "", now, now),
            )
            conn.execute(
                "INSERT INTO interactions(user_id, at, kind) VALUES(?,?,?)",
                (user.id, now, kind),
            )

    def stats(self) -> tuple[int, int, int, int, sqlite3.Row | None]:
        now = datetime.now()
        today = now.date().isoformat()
        week_ago = (now - timedelta(days=7)).isoformat(timespec="seconds")
        with closing(self._conn()) as conn:
            total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            active = conn.execute(
                "SELECT COUNT(*) FROM users WHERE last_seen LIKE ?", (today + "%",)
            ).fetchone()[0]
            today_i = conn.execute(
                "SELECT COUNT(*) FROM interactions WHERE at LIKE ?", (today + "%",)
            ).fetchone()[0]
            week_i = conn.execute(
                "SELECT COUNT(*) FROM interactions WHERE at >= ?", (week_ago,)
            ).fetchone()[0]
            last = conn.execute(
                "SELECT username, first_name FROM users ORDER BY joined DESC LIMIT 1"
            ).fetchone()
        return total, active, today_i, week_i, last

    def users(self) -> list[sqlite3.Row]:
        """All users, oldest join date first."""
        with closing(self._conn()) as conn:
            return conn.execute(
                "SELECT id, username, first_name, joined FROM users ORDER BY joined ASC, id ASC"
            ).fetchall()

    def user_ids(self) -> list[int]:
        with closing(self._conn()) as conn:
            return [r[0] for r in conn.execute("SELECT id FROM users")]

    def mark_blocked(self, user_id: int) -> None:
        with closing(self._conn()) as conn, conn:
            conn.execute("UPDATE users SET blocked=1 WHERE id=?", (user_id,))

    # file_id cache: a file is uploaded to Telegram once, later sends reuse its id

    def cache_get(self, key: str, sig: tuple[int, int]) -> str | None:
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT file_id, size, tag FROM file_cache WHERE key=?", (key,)
            ).fetchone()
        if row and (row["size"], row["tag"]) == sig:
            return row["file_id"]
        return None

    def cache_put(self, key: str, sig: tuple[int, int], file_id: str | None) -> None:
        if not file_id:
            return
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "INSERT OR REPLACE INTO file_cache(key, size, tag, file_id) VALUES(?,?,?,?)",
                (key, sig[0], sig[1], file_id),
            )

    def cache_del(self, key: str) -> None:
        with closing(self._conn()) as conn, conn:
            conn.execute("DELETE FROM file_cache WHERE key=?", (key,))
