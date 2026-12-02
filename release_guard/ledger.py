"""Application-owned SQLite ledger linking request_id to OpenMinion runtime IDs."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class AuditLedger:
    """Stores application request records alongside OpenMinion session/trace/result IDs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS release_audits (
                    request_id TEXT PRIMARY KEY,
                    repo_path TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    trace_id TEXT,
                    result_id TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    summary TEXT
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def record_start(self, *, request_id: str, repo_path: str, session_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO release_audits
                (request_id, repo_path, session_id, status, created_at)
                VALUES (?, ?, ?, 'running', ?)
                """,
                (request_id, repo_path, session_id, now),
            )

    def record_finish(
        self,
        *,
        request_id: str,
        trace_id: str | None,
        result_id: str | None,
        status: str,
        summary: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE release_audits
                SET trace_id = ?, result_id = ?, status = ?, summary = ?
                WHERE request_id = ?
                """,
                (trace_id, result_id, status, summary, request_id),
            )
