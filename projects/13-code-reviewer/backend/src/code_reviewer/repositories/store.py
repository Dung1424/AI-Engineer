"""Kho lưu trữ SQLite cho lịch sử Review PR (hỗ trợ lưu, xem lại, xóa từng bản hoặc xóa tất cả)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from code_reviewer.domain.models import ReviewReport


class ReviewStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_kind TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    decision TEXT NOT NULL,
                    findings_count INTEGER NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, report: ReviewReport) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO reviews
                (id, title, source_kind, created_at, score, decision, findings_count, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.id,
                    report.title,
                    report.source_kind,
                    report.created_at,
                    report.score,
                    report.decision,
                    len(report.findings),
                    report.model_dump_json(),
                ),
            )
            conn.commit()

    def list_recent(self, limit: int = 30) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, source_kind, created_at, score, decision, findings_count
                FROM reviews
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get(self, review_id: str) -> ReviewReport | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM reviews WHERE id = ?", (review_id,)
            ).fetchone()
        if not row:
            return None
        return ReviewReport.model_validate_json(row["payload_json"])

    def delete(self, review_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
            conn.commit()
            return cur.rowcount > 0

    def clear_all(self) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM reviews")
            conn.commit()
            return cur.rowcount
